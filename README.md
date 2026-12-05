# Anima

Anima is a local-first, self-hosted AI companion platform. Luna is its first character. Her personality lives in a JSON character definition, and the language model runs in a separate inference process.

The current app provides streamed text chat, assistant Markdown, five expression portraits with transitions, and SQLite-backed conversations. The sidebar lets you create, select, rename, and delete conversations. Opening a conversation restores its transcript and last saved expression. Cross-conversation memory, profiles, voice, and 3D avatars are planned.

## Run locally

Use Python 3.10 and Node.js 20.19+ on the 20.x line or Node.js 22.12+. Start a self-hosted llama.cpp server with an OpenAI-compatible chat-completions endpoint. Anima defaults to `http://127.0.0.1:8080/v1`. For a separate inference laptop, set `LLM_BASE_URL` to its private address, including `/v1`, and set `LLM_MODEL` to the identifier expected by that server.

The current deployment target is Qwen3-8B Q4_K_M on a Debian CPU inference host with a reported 4,096-token context. The inference server controls both the GGUF and effective context size.

### Backend

Set `DATA_DIR` in `backend/.env` or the process environment to an absolute path outside the checkout for personal conversations. The default `backend/data/` is gitignored. Alembic and FastAPI use the same path, so apply migrations with the same settings the backend will use.

Windows PowerShell, from the repository root

```powershell
cd backend
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m alembic upgrade head
.\.venv\Scripts\python.exe -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux, from the repository root

```sh
cd backend
python3.10 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B -m alembic upgrade head
.venv/bin/python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend

In a second terminal, from the repository root

```sh
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints. The development server proxies `/api` to port 8000. Create a conversation before sending the first message. For a self-hosted build, serve `frontend/dist` from the same origin that forwards `/api` to FastAPI and allows NDJSON to stream without buffering. Keep both services on trusted interfaces because the application API currently has no authentication.

## Backend configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATA_DIR` | `backend/data/` | Directory containing `anima.db`. Relative values resolve from `backend/`. |
| `LLM_BASE_URL` | `http://127.0.0.1:8080/v1` | Base URL for the OpenAI-compatible endpoint. |
| `LLM_MODEL` | `qwen3-8b` | Model identifier sent in requests. |
| `LLM_TIMEOUT` | `300` | HTTPX timeout in seconds. |
| `LLM_MAX_TOKENS` | `1024` | Requested maximum completion tokens. |
| `LLM_TEMPERATURE` | `0.7` | Sampling temperature. |
| `APP_ENV` | `development` | Loaded into settings and currently unused. |

Process environment variables take precedence over `backend/.env`. Keep that file, databases, and model weights out of Git.

## Checks and documentation

- Backend, from `backend/` with the virtual environment active — `python -B -m pytest -p no:cacheprovider`.
- Frontend, from `frontend/` — `npm run lint` and `npm run build`.
- [Architecture and repository findings](docs/ARCHITECTURE.md)
- [Roadmap and context-window milestone](docs/ROADMAP.md)
- [Repository working rules](AGENTS.md)
