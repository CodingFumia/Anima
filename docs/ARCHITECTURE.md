# Architecture

Anima owns the application, transcript, and presentation. Luna's identity comes from a character definition. The inference provider generates replies using the selected model.

## Components

| Component | Current responsibility |
| --- | --- |
| [React workspace](../frontend/src/App.tsx) | Selects Luna by ID and renders the conversation sidebar, the character portrait, and chat. The conversation hook manages state, appends streamed text, and restores server state. |
| [FastAPI application](../backend/app/main.py) | Exposes character lookup, conversation CRUD, stateless and persistent chat, and a process health route. |
| [Character service](../backend/app/characters/service.py) | Loads and validates a JSON definition by ID, builds a system prompt, and filters caller-supplied system messages out of chat history. |
| [Inference adapter](../backend/app/inference/llama_cpp.py) | Uses HTTPX to call an OpenAI-compatible chat-completions endpoint. For streams, it reads SSE `data:` lines, emits text deltas, and expects the upstream `[DONE]` marker. |
| [Conversation service](../backend/app/conversations/service.py) | Reads and writes conversations and messages through SQLAlchemy 2. Commits completed exchanges and updates titles and timestamps. |
| [SQLite and Alembic](../backend/app/database/session.py) | Shares the configured database path between runtime and migrations. Enables foreign keys and sets a 30-second busy timeout per SQLite connection. |

[Luna's definition](../backend/config/characters/luna.json) supplies her personality, behavior, default `idle` expression, and five artwork paths. The character API exposes display metadata. The browser serves the matching local PNGs and fades between portraits. Thinking and responding are UI states driven by the current request.

## Persistent chat

1. The browser posts the latest user text to `POST /api/chat/conversations/{conversation_id}/stream`.
2. FastAPI trims the input, loads the conversation and its complete transcript in message ID order, and resolves its character. It prepends the character system prompt, including expression instructions, and submits all prior user and assistant messages plus the new user text.
3. The [expression parser](../backend/app/characters/expression_parser.py) consumes an optional leading marker such as `[happy]` or `[expression:happy]`. The backend sends `expression` and `token` events as NDJSON records. Assistant dialogue is rendered as Markdown with embedded images disabled.
4. After the provider finishes and returns nonblank dialogue, the backend commits the user and assistant rows together and stores the assistant's expression. It emits `done` after the commit. In-stream failures surface as an `error` event when the connection remains open.
5. The browser fetches the persisted transcript and refreshes the sidebar. On ambiguous failure, it attempts to reload the conversation and infer whether the exchange was saved. Restoring a conversation selects the latest assistant expression if the current character definition still supports it.

The original stateless endpoints, `POST /api/chat` and `POST /api/chat/stream`, take their history from the caller and do not write transcripts. Only streaming endpoints request expression markers. The React workspace uses the persistent route.

## Storage and deployment

- The schema has `conversations` and `messages`. Conversations carry a character ID and title. Messages carry role, dialogue, timestamp, and an optional expression. Conversation deletion cascades to its messages. The initial [Alembic revision](../backend/migrations/versions/da582606c773_create_conversations_and_messages.py) creates both tables.
- Conversation lists can be filtered by character and are ordered by last update. A first successful exchange can replace the default title with up to 60 characters from the user's message. Timestamps are stored as naive UTC, which the sidebar interprets explicitly.
- Vite proxies `/api` in development. FastAPI does not serve the built frontend. The backend communicates directly with the configured inference server. `GET /api/health` reports process liveness only.
- Stored history is scoped by conversation. The schema has no profiles or cross-conversation memory. The reported Debian deployment, Qwen3 quantization, and effective context are external to this repository.

## Audit findings

| Priority | Finding | Source |
| --- | --- | --- |
| High | Every chat route sends the full available history. `LLM_MAX_TOKENS` caps output only. The persistent route's 8,000-character input cap cannot ensure that the character prompt, latest input, and completion fit a 4,096-token context. | [Chat routes](../backend/app/api/chat.py), [settings](../backend/app/core/config.py) |
| High | The API has no authentication or ownership checks. The browser lock applies to a single workspace instance. Two tabs can generate from the same history and commit in completion order, and deletion during a stream can race with the final save. Retries have no server-side idempotency key. | [Chat route](../backend/app/api/chat.py), [conversation routes](../backend/app/api/conversations.py), [browser hook](../frontend/src/hooks/useConversation.ts) |
| Medium | A plain bracketed word at the start of a reply is consumed as a short expression marker even when it is unknown. A reply starting with `[Luna](...)`, for example, loses the Markdown link label. Marker whitespace handling can also vary by chunk boundary. | [Expression parser](../backend/app/characters/expression_parser.py) |
| Medium | Character data is separate from the model, but the shared character prompt always appends the Qwen-style `/no_think` directive and uses hard-coded Luna-style examples for expression formatting. The API also constructs its only provider at module scope. These details complicate character and provider interchange. | [Character service](../backend/app/characters/service.py), [chat routes](../backend/app/api/chat.py) |
| Medium | Persistent chat loads the entire transcript once for generation and again at save time through the same eager-loading service. Rename and deletion likewise load all messages, and the browser reloads and renders the full transcript. Long chats will continue to incur storage and rendering costs after the inference payload is bounded. | [Conversation service](../backend/app/conversations/service.py), [browser hook](../frontend/src/hooks/useConversation.ts), [chat panel](../frontend/src/components/ChatPanel.tsx) |
| Medium | The two streaming routes duplicate parser and event handling. The provider ignores upstream finish reasons, so a response cut at the completion limit can be committed as a completed exchange. The persistent route hides unexpected exceptions behind a generic event without logging them. | [Chat routes](../backend/app/api/chat.py), [llama.cpp adapter](../backend/app/inference/llama_cpp.py) |
| Medium | The sidebar exits rename mode after a failed request because the shared operation helper absorbs the error. Chat recovery identifies a saved exchange by matching text and position, which is ambiguous under concurrent writes. | [Sidebar](../frontend/src/components/ConversationSidebar.tsx), [browser hook](../frontend/src/hooks/useConversation.ts) |
| Medium | A former `backend/.env` remains in Git history. Its values were outside the audit. Current ignore rules cover environment files and common SQLite paths, but do not cover GGUF files or Python bytecode. There are 26 tracked bytecode files and tracked backend IDE metadata. | [Root ignore file](../.gitignore), Git history and index |
| Low | Starter assets and the generic Vite README remain in the frontend. The package has build and lint scripts but no automated frontend test script. | [Frontend package](../frontend/package.json), [starter README](../frontend/README.md) |

## Verification and coverage

The repository contains ten tests for the expression parser. They cover recognized, unknown, missing, incomplete, split, and uppercase markers. Gaps include leading Markdown, line breaks split around a marker, and whitespace at stream boundaries.

The highest-value missing integration tests use a fake inference provider and a migrated temporary SQLite database. Cover conversation CRUD, message order, expression restoration, successful commit before `done`, and failure before commit. Also cover malformed or truncated provider SSE, interrupted browser NDJSON and split UTF-8, concurrent or repeated sends, and failed rename or post-stream reconciliation.

The audit ran all ten parser tests on Python 3.10.6. A fresh temporary SQLite database upgraded to Alembic head, and `alembic check` found no schema changes to generate. The frontend build succeeded on Node.js 22.12.0, and Oxlint reported one React effect dependency warning in `useConversation.ts`. Live inference on the Debian host remains unverified.
