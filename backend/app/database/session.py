from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


settings.DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

DATABASE_URL = URL.create(
    drivername="sqlite",
    database=str(settings.DATABASE_PATH)
)

engine = create_engine(
    DATABASE_URL,
    hide_parameters=True,
    connect_args={
        "check_same_thread": False,
        "timeout": 30
    }
)


@event.listens_for(engine, "connect")
def configure_sqlite(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()

    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA busy_timeout = 30000")

    cursor.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def get_db():

    with SessionLocal() as session:
        yield session
