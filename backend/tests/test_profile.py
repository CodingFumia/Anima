from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import session as database
from app.database.base import Base
from app.main import app
from app.profiles.service import profile_service
from app.schemas.profile import ProfileUpdate


@pytest.fixture
def profile_workspace(monkeypatch):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)

    def test_db():
        with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, database.get_db, test_db)
    with TestClient(app) as client:
        yield client, sessions
    engine.dispose()


def test_empty_profile_can_be_read_or_reset(profile_workspace):
    client, sessions = profile_workspace
    empty = client.get("/api/profile")

    assert empty.status_code == 200
    assert len(empty.json()) == 9
    assert all(value is None for value in empty.json().values())
    assert client.patch("/api/profile", json={}).json() == empty.json()
    assert client.delete("/api/profile").json() == empty.json()
    with sessions() as db:
        assert db.execute(text("SELECT count(*) FROM user_profile")).scalar_one() == 0


def test_normalized_profile_persists_and_partial_update_preserves_fields(profile_workspace):
    client, sessions = profile_workspace
    response = client.patch("/api/profile", json={
        "display_name": "  Ada   Rivera  ",
        "preferred_nickname": " Ada ",
        "pronouns": " she / her ",
        "preferred_language": "English",
        "interests": " Rust \n and   astronomy ",
        "personal_description": "Local developer 🚀",
        "communication_preferences": " Be concise ",
    })
    assert response.status_code == 200
    saved = response.json()
    assert saved["display_name"] == "Ada Rivera"
    assert saved["interests"] == "Rust and astronomy"
    assert saved["personal_description"] == "Local developer 🚀"
    assert saved["created_at"] and saved["updated_at"]

    with sessions() as db:
        assert profile_service.get(db).model_dump(mode="json") == saved

    updated = client.patch("/api/profile", json={"preferred_language": " Deutsch "}).json()
    assert client.get("/api/profile").json() == updated
    assert updated["preferred_language"] == "Deutsch"
    assert updated["pronouns"] == "she / her"
    assert updated["created_at"] == saved["created_at"]
    assert updated["updated_at"] >= saved["updated_at"]


@pytest.mark.parametrize("changes", [
    {"display_name": "x" * 81},
    {"personal_description": "😀" * 501},
    {"pronouns": 3},
    {"interests": ["Python"]},
    {"display_name": "Ada\x00"},
    {"updated_at": "2026-01-01"},
    {"unknown": "value"},
])
def test_invalid_profile_patch_has_no_partial_write(profile_workspace, changes):
    client, _ = profile_workspace
    original = client.patch("/api/profile", json={"preferred_nickname": "Ada"}).json()
    response = client.patch("/api/profile", json={**changes, "preferred_nickname": "Changed"})

    assert response.status_code == 422
    assert client.get("/api/profile").json() == original


def test_field_clearing_and_reset(profile_workspace):
    client, _ = profile_workspace
    original = client.patch("/api/profile", json={
        "display_name": "Ada", "pronouns": "she/her", "interests": "Chess",
    }).json()

    cleared = client.patch("/api/profile", json={"display_name": None, "pronouns": " \t "}).json()
    assert cleared["display_name"] is None
    assert cleared["pronouns"] is None
    assert cleared["interests"] == "Chess"

    response = client.delete("/api/profile")
    assert response.status_code == 200
    reset = response.json()
    assert reset["created_at"] == original["created_at"]
    assert reset["updated_at"] >= cleared["updated_at"]
    assert all(value is None for key, value in reset.items() if not key.endswith("_at"))
    assert client.get("/api/profile").json() == reset


def test_profile_migration_preserves_existing_conversation(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'anima.db').as_posix()}"
    engine = create_engine(url)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "DATABASE_URL", engine.url)
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    command.upgrade(config, "da582606c773")
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO conversations VALUES "
            "('old', 'luna', 'Old chat', '2026-01-01', '2026-01-01')"
        ))
        connection.execute(text(
            "INSERT INTO messages (conversation_id, role, content, expression, created_at) "
            "VALUES ('old', 'assistant', 'A saved reply', 'happy', '2026-01-01')"
        ))

    command.upgrade(config, "head")
    command.check(config)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT title FROM conversations")).scalar_one() == "Old chat"
        assert connection.execute(text("SELECT content, expression FROM messages")).one() == (
            "A saved reply", "happy",
        )
        assert connection.execute(text("SELECT count(*) FROM user_profile")).scalar_one() == 0
    with sessionmaker(bind=engine)() as db:
        profile_service.update(db, ProfileUpdate(display_name="Ada"))
    engine.dispose()

    reopened = create_engine(url)
    with sessionmaker(bind=reopened)() as db:
        assert profile_service.get(db).display_name == "Ada"
        profile_service.reset(db)
        assert db.execute(text("SELECT content FROM messages")).scalar_one() == "A saved reply"
    reopened.dispose()
