# Roadmap

## Next milestone · Context-window management

Long conversations should continue past the inference server's context limit while SQLite retains the complete transcript. Begin with a rolling window of recent exchanges on the persistent chat route used by the browser. The reported deployment has 4,096 context tokens and the app requests up to 1,024 completion tokens by default. That leaves at most 3,072 prompt tokens before a safety margin, including the character prompt and chat-template overhead.

### Proposed implementation

1. **Verify the active inference slot.** Confirm the deployed llama.cpp build, the effective context available to a single request, the deployed model's chat template, and how the server accounts for output and special tokens. Add a validated backend context setting tied to that effective limit. Use the same completion reserve in selection and in the inference request.
2. **Count the prompt the provider will actually send.** Give the context selector an injectable token counter. Keep template and tokenizer knowledge in the inference layer. Prefer counting the rendered chat prompt with the deployed tokenizer, including role separators, special tokens, and the generation prefix. Verify what the installed server can provide before choosing an integration. If exact counting is unavailable, validate a conservative local estimate against that deployment, leave explicit headroom, and track estimated counts as such. Avoid repeated network tokenization calls per history turn.
3. **Select the newest complete exchanges that fit.** Always include the character system prompt and the current user message. Take a contiguous suffix of whole user/assistant pairs, emit it in chronological order, and stop at the first older pair that cannot fit. Count the assembled candidate before generation. If the required prompt alone exceeds the budget, return an actionable HTTP 422 before opening the stream so the browser can restore the draft. Handle invalid deployment settings and counting failures separately from user input errors.
4. **Keep selection scoped to inference.** Preserve the full transcript returned by the conversation API and the existing exchange transaction. Keep the two stateless routes compatible in the first increment. Decide on a budget and validation policy for caller-supplied histories before offering those endpoints more broadly.
5. **Measure on the reported CPU host.** Use synthetic conversations that cross the current limit. Record final prompt size, configured reserve, selected and omitted turn counts, and time to first generated text. Keep dialogue out of logs. Use the results to decide whether to optimize transcript queries as a follow-up.

### Acceptance checks

- Short conversations send all existing turns. A long transcript sends only the newest complete pairs that fit, in message ID order. A too-large newest history pair can leave only the system prompt and current input.
- For the measured deployment, prompt tokens plus the reserved completion and margin are within the effective context. Tests cover exact fit, a one-token overflow, template overhead, Unicode, Markdown, and invalid settings.
- An oversized latest message calls no generation endpoint and adds no message rows. Its validation error reaches the composer with the draft available for editing.
- A fake-provider integration test verifies the exact selected message sequence, `expression` and `token` delivery, and `done` after the database commit. Conversation detail and reload still return older turns and the saved expression. A provider failure adds no exchange.
- A live smoke test using synthetic data on the deployment completes a conversation with a stored history larger than the context window.

This milestone needs no schema migration. Summarization, recall across conversations, history pagination, and provider interchange beyond token counting can follow independently.

## Later milestones

| Order | Milestone | Scope |
| --- | --- | --- |
| 2 | Persistent user profiles | Add local profiles and associate them with conversations. Use an Alembic migration that preserves and assigns existing conversations. |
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
