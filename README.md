# Anima

Anima is a local-first, self-hosted AI companion platform. Luna is its first character. Her personality lives in a JSON character definition, and the language model runs in a separate inference process.

The current app provides streamed text chat, assistant Markdown, five expression portraits with transitions, and SQLite-backed conversations. The sidebar lets you create, select, rename, and delete conversations. Opening a conversation restores its transcript and last saved expression. Cross-conversation memories, voice, and 3D avatars are planned.

Anima v0.5.0 adds a persistent profile for the single local user. Open **Profile settings** from the gear button in the header. Fields are optional. Save a blank field to clear it, or use **Reset profile** to clear every field. Characters can use the saved details in new replies across conversations.

Anima budgets inference prompts across all chat endpoints. It keeps the character prompt, the latest user message, and the newest whole exchanges that fit. Profile information uses a limited portion of that budget and can be omitted from a reply when space is tight. The full transcript remains available in the conversation UI. If the required prompt exceeds the budget, the API returns HTTP 422 and no exchange is saved.

## Run locally

Use Python 3.10 and Node.js 20.19+ on the 20.x line or Node.js 22.12+. Start a self-hosted llama.cpp server with an OpenAI-compatible chat-completions endpoint. Anima defaults to `http://127.0.0.1:8080/v1`. For a separate inference laptop, set `LLM_BASE_URL` to its private address, including `/v1`, and set `LLM_MODEL` to the identifier expected by that server.

The current deployment target is Qwen3-8B Q4_K_M on a Debian CPU inference host with a reported 4,096-token context. The inference server controls both the GGUF and effective context size.

### Backend

Set `DATA_DIR` in `backend/.env` or the process environment to an absolute path outside the checkout for personal conversations and profile data. The default `backend/data/` is gitignored. Alembic and FastAPI use the same path. Apply `alembic upgrade head` with that data directory before starting v0.5.0. The migration adds the profile table alongside existing conversations.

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
| `LLM_CONTEXT_WINDOW` | `4096` | Effective context in tokens available to one request on the inference server. Match the per-request capacity of your deployment. |
| `LLM_MAX_TOKENS` | `1024` | Maximum completion tokens and space reserved for the reply. Must be positive and below `LLM_CONTEXT_WINDOW`. |
| `LLM_TEMPERATURE` | `0.7` | Sampling temperature. |
| `APP_ENV` | `development` | Loaded into settings and currently unused. |

Process environment variables take precedence over `backend/.env`. Keep that file, databases, and model weights out of Git.

The defaults leave up to 3,072 tokens for the complete rendered prompt. Anima uses llama.cpp's chat token-count endpoint or its template and tokenizer endpoints when available. Otherwise it budgets one token per UTF-8 byte plus formatting headroom, which can retain less history. Enable INFO logging for `app.context` in your server logging configuration to see token counts and the number of messages omitted from prompts.

Profile details selected for a reply are sent to the configured inference server as context. Resetting the profile clears its stored fields and future profile context. Replies that already mentioned those details remain in their conversation transcripts.

## Checks and documentation

- Backend, from `backend/` with the virtual environment active — `python -B -m pytest -p no:cacheprovider`.
- Frontend, from `frontend/` — `npm run lint` and `npm run build`.
- [Architecture and repository findings](docs/ARCHITECTURE.md)
- [Roadmap and completed milestones](docs/ROADMAP.md)
- [Repository working rules](AGENTS.md)
