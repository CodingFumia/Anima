# Architecture

Anima owns the application, transcript, and presentation. Luna's identity comes from a character definition. The inference provider generates replies using the selected model.

## Components

| Component | Current responsibility |
| --- | --- |
| [React workspace](../frontend/src/App.tsx) | Selects Luna by ID and renders the sidebar, character portrait, chat, and profile settings. The conversation hook manages state, appends streamed text, and restores server state. |
| [FastAPI application](../backend/app/main.py) | Exposes character lookup, conversation CRUD, profile management, stateless and persistent chat, and a process health route. |
| [Character service](../backend/app/characters/service.py) | Loads and validates a JSON definition by ID, builds a system prompt, and filters caller-supplied system messages out of chat history. |
| [Context service](../backend/app/context.py) | Budgets the prompt before inference and retains the newest whole exchanges that fit around the required messages. Accepts an injectable async token counter. |
| [Inference adapter](../backend/app/inference/llama_cpp.py) | Uses HTTPX to call an OpenAI-compatible chat-completions endpoint. For streams, it reads SSE `data:` lines, emits text deltas, and expects the upstream `[DONE]` marker. |
| [Conversation service](../backend/app/conversations/service.py) | Reads and writes conversations and messages through SQLAlchemy 2. Commits completed exchanges and updates titles and timestamps. |
| [Profile service](../backend/app/profiles/service.py) | Reads, updates, and resets the single local profile independently of conversations and characters. |
| [SQLite and Alembic](../backend/app/database/session.py) | Shares the configured database path between runtime and migrations. Enables foreign keys and sets a 30-second busy timeout per SQLite connection. |

[Luna's definition](../backend/config/characters/luna.json) supplies her warm, curious personality, occasional tsundere behavior, default `idle` expression, and five artwork paths. The character API exposes display metadata. The browser serves the matching local PNGs and fades between portraits. Thinking and responding are UI states driven by the current request.

The character system prompt grounds personal claims in the supplied local profile and available user statements. Earlier assistant replies carry no evidentiary weight about the user. Long-term memories are a future source.

## Persistent chat

1. The browser posts the latest user text to `POST /api/chat/conversations/{conversation_id}/stream`.
2. FastAPI trims the input, loads the transcript in message ID order, resolves its character, and reads the current local profile. The context service reserves completion tokens and builds the prompt from the character system message, optional profile data, selected exchanges, and latest user message. The backend returns HTTP 422 before opening the stream if the required messages exceed the budget.
3. The prompt requests one expression marker on the opening line. The [expression parser](../backend/app/characters/expression_parser.py) activates the first valid marker and suppresses further controls, including split markers within dialogue or at the end. Common Markdown links, inline and fenced code, and escaped brackets can carry literal markers. A bare name in square brackets is interpreted as a control when it matches a configured expression. The backend sends one `expression` event and streams dialogue through `token` events. If no valid marker appears, the default expression is sent at stream completion. Embedded Markdown images are disabled.
4. After the provider finishes and returns nonblank dialogue, the backend commits the user and assistant rows together and stores the assistant's expression. It emits `done` after the commit. In-stream failures surface as an `error` event when the connection remains open.
5. The browser fetches the persisted transcript and refreshes the sidebar. On ambiguous failure, it attempts to reload the conversation and infer whether the exchange was saved. Restoring a conversation selects the latest assistant expression if the current character definition still supports it.

The stateless endpoints, `POST /api/chat` and `POST /api/chat/stream`, apply the same budget to caller-supplied history. They keep the latest user message and any trailing assistant prefill. When there is no user message, the supplied dialogue is treated as required. Only streaming endpoints request expression markers. The React workspace uses the persistent route.

## Context budgeting

- The prompt budget is `LLM_CONTEXT_WINDOW - LLM_MAX_TOKENS`. The latter also sets `max_tokens` on outgoing generation requests. Configure the window to the inference server's effective per-request capacity.
- All three chat routes pass the current profile through the same context selector. Populated fields appear as quoted data in a separate section of the character's system message. The profile section is limited to 256 prompt tokens, one eighth of the prompt budget, and the space left by the required messages, whichever is smallest. If the full section exceeds that allowance, the selector tries a smaller set of complete fields and can omit the section. The existing counter or its local estimate verifies the assembled prompt before history selection.
- The llama.cpp adapter first tries `/v1/chat/completions/input_tokens`. On older servers it can render via `/apply-template` and count that prompt via `/tokenize` with special tokens enabled. The adapter sends the same chat payload used for generation. These requests perform tokenization without generation. [llama.cpp server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#post-v1chatcompletionsinput_tokens-token-counting)
- The selector grows the recent suffix and narrows the search after a candidate exceeds the budget. It counts every candidate as a complete prompt and keeps chronology. If the server count is unavailable, the selector restarts with a local estimate of one token per UTF-8 byte, 16 per message for framing, and 32 per prompt for fixed overhead. This estimate can reject messages that would fit with the deployed tokenizer and can vary in accuracy with other chat templates.
- The `app.context` logger records the counting method, prompt and completion budgets, prompt size, and history message counts at INFO. These records contain no dialogue or identifiers. Stored transcripts and expression metadata are unaffected by selection.

## Storage and deployment

- The schema has `conversations` and `messages`. Conversations carry a character ID and title. Messages carry role, dialogue, timestamp, and an optional expression. Conversation deletion cascades to its messages. The initial [Alembic revision](../backend/migrations/versions/da582606c773_create_conversations_and_messages.py) creates both tables.
- Conversation lists can be filtered by character and are ordered by last update. A first successful exchange can replace the default title with up to 60 characters from the user's message. Timestamps are stored as naive UTC, which the sidebar interprets explicitly.
- Vite proxies `/api` in development. FastAPI does not serve the built frontend. The backend communicates directly with the configured inference server. `GET /api/health` reports process liveness only.
- Stored history is scoped by conversation. The [profile migration](../backend/migrations/versions/3d64aab51f28_add_user_profile.py) adds a separate singleton table to the same database. Conversations and characters carry no profile foreign key. Cross-conversation memory extraction and retrieval remain planned.

## Profile API

| Endpoint | Behavior |
| --- | --- |
| `GET /api/profile` | Returns all seven fields and the timestamps. Before the first write, all values are `null`. |
| `PATCH /api/profile` | Validates and updates only the supplied fields. Whitespace is collapsed and trimmed. Explicit `null` and blank values clear fields. |
| `DELETE /api/profile` | Resets all profile fields and returns the empty profile. A previously saved profile retains its creation timestamp and receives a new update timestamp. |

Profile timestamps are UTC, stored with the same naive convention as conversation timestamps. The [settings dialog](../frontend/src/components/ProfileSettings.tsx) holds a separate draft and keeps it available after a failed save. Profile edits apply to later inference requests. Earlier transcript messages can still contain previously disclosed details. Anima sends profile context to the configured inference server and omits the values from its application logs.

## Audit findings

| Priority | Finding | Source |
| --- | --- | --- |
| High | The API has no authentication or ownership checks. The browser lock applies to a single workspace instance. Two tabs can generate from the same history and commit in completion order, and deletion during a stream can race with the final save. Retries have no server-side idempotency key. | [Chat route](../backend/app/api/chat.py), [conversation routes](../backend/app/api/conversations.py), [browser hook](../frontend/src/hooks/useConversation.ts) |
| Medium | The shared character prompt always appends the Qwen-style `/no_think` directive, and the API constructs its only provider at module scope. These details complicate provider interchange. | [Character service](../backend/app/characters/service.py), [chat routes](../backend/app/api/chat.py) |
| Medium | Persistent chat loads the entire transcript once before selection and again at save time through the same eager-loading service. Rename and deletion likewise load all messages, and the browser reloads and renders the full transcript. | [Conversation service](../backend/app/conversations/service.py), [browser hook](../frontend/src/hooks/useConversation.ts), [chat panel](../frontend/src/components/ChatPanel.tsx) |
| Medium | The two streaming routes duplicate parser and event handling. The provider ignores upstream finish reasons, so a response cut at the completion limit can be committed as a completed exchange. The persistent route hides unexpected exceptions behind a generic event without logging them. | [Chat routes](../backend/app/api/chat.py), [llama.cpp adapter](../backend/app/inference/llama_cpp.py) |
| Medium | The sidebar exits rename mode after a failed request because the shared operation helper absorbs the error. Chat recovery identifies a saved exchange by matching text and position, which is ambiguous under concurrent writes. | [Sidebar](../frontend/src/components/ConversationSidebar.tsx), [browser hook](../frontend/src/hooks/useConversation.ts) |
| Medium | A former `backend/.env` remains in Git history. Its values were outside the audit. Current ignore rules cover environment files and common SQLite paths, but do not cover GGUF files or Python bytecode. There are 26 tracked bytecode files and tracked backend IDE metadata. | [Root ignore file](../.gitignore), Git history and index |
| Low | Starter assets and the generic Vite README remain in the frontend. The package has build and lint scripts but no automated frontend test script. | [Frontend package](../frontend/package.json), [starter README](../frontend/README.md) |

## Verification and coverage

Character prompt tests check grounding with and without expression instructions. Parser tests cover recognized, unknown, missing, and incomplete markers, plus repeated markers and common Markdown across chunk boundaries.

Context tests cover whole exchanges, exact fit, overflow, Unicode fallback, and invalid budgets. Mock HTTP tests cover llama.cpp token counting and fallback. Chat route tests use a fake provider and disposable SQLite data to check selection, expression events, persistence, rejection before generation, and history preservation after inference failure.

Profile tests cover empty reads, normalized partial writes, validation, clearing, reset, database reopening, and a migration over an existing conversation. Chat tests verify profile context in all three chat routes and across separate conversations and characters. Context tests verify that large profiles fit their own allowance or are omitted while required messages are preserved.

A live tokenizer check on the configured server confirmed a 4,096-token default context. A synthetic transcript with 24 exchanges rendered to 6,200 tokens. The selected 11 exchanges rendered to 3,048 tokens against a 3,072-token prompt budget. The next older exchange exceeded the budget. The check performed tokenization only.

Remaining gaps include broader conversation CRUD and expression restoration coverage, malformed or truncated provider SSE, interrupted browser NDJSON and split UTF-8, concurrent or repeated sends, and failed rename or post-stream reconciliation.
