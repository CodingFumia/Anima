# Roadmap

## Shipped in v0.4.1 · Context-window management

All chat routes cap the inference prompt while SQLite retains the full transcript. The default 4,096-token context and 1,024-token generation reserve leave 3,072 tokens for the rendered prompt. The context service keeps the character prompt and latest input, selects the newest whole exchanges that fit, and returns HTTP 422 before generation if the required input is oversized. The [architecture](ARCHITECTURE.md#context-budgeting) describes the tokenizer and local fallback.

Unit and integration tests cover selection boundaries, fallback, preserved expressions and transcripts, and rejection or failure before persistence. The configured server's tokenizer verified prompt selection against its 4,096-token default context. Measuring time to first generated token for long conversations remains a deployment follow-up. Long transcripts still load in full from SQLite and render in full in the browser.

## Shipped in v0.5.0 · Persistent local user profile

Anima has one editable profile stored in the configured SQLite database. All characters share its optional details across chats and restarts. Profile context is budgeted separately from required instructions, and the profile has no ownership or account relationships.

## Upcoming milestones

| Order | Milestone | Scope |
| --- | --- | --- |
| 3 | Manual memory management | Let the user create, inspect, edit, and delete memories scoped to the relevant profile and character. |
| 4 | Automatic memory extraction | Propose durable memories from conversations with provenance and user control. |
| 5 | Relevant memory retrieval | Retrieve profile- and character-scoped memories within a dedicated part of the prompt budget. |
| 6 | Local text-to-speech | Add a self-hosted speech output adapter with bounded latency. |
| 7 | Local speech-to-text | Add local transcription as another chat input. |
| 8 | Animated character and lip synchronization | Drive character motion and mouth timing using the speech and expression signals. |
| 9 | Simulated emotional continuity | Persist character state with explicit scope and transitions. |
| 10 | Interactive 3D avatars and environments | Add avatar and scene rendering over the existing conversation and expression interfaces. |
| 11 | Optional Unity and VR integration | Expose the integration through optional clients. |

Before sharing access beyond a trusted single-user setup, define conversation ownership, authentication, and server-side coordination for concurrent sends and deletion. Add retry semantics when coordinating writes. The [architecture audit](ARCHITECTURE.md#audit-findings) lists the current bugs and test gaps.
