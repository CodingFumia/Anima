# Working on Anima

Anima is the platform. Luna is the character. The language model is the interchangeable inference engine.

## Architecture and data

- Keep character identity, transcripts, and future memory independent of the model. Put provider-specific prompt controls, tokenization, and transport details behind the inference boundary.
- Keep runtime dependencies self-hostable. Support Python 3.10, Windows development, and Linux deployment. Prefer the existing FastAPI, SQLite, and React stack.
- Keep personal data, databases, secrets, and model weights outside Git. Set `DATA_DIR` to an external directory for real conversations. Use disposable databases and synthetic data for tests.
- Preserve existing conversation history. Get explicit authorization before deleting real conversations, removing a database, or running a migration that discards history. Use Alembic for schema changes and verify upgrades against existing data in a disposable copy.
- Preserve the existing UI design unless a design change is requested. Keep the NDJSON event contract and the commit-before-`done` guarantee for persisted chat.

## Development

- Read [the architecture](docs/ARCHITECTURE.md) and [the roadmap](docs/ROADMAP.md) before changing chat, storage, or inference.
- Add meaningful regression tests for new behavior. Stub inference for routine tests and use a temporary SQLite database for persistence tests.
- From `backend/`, run `python -B -m pytest -p no:cacheprovider` in the project virtual environment. From `frontend/`, run `npm run lint` and `npm run build` for frontend changes.

See the [README](README.md) for setup and configuration.
