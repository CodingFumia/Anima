import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from app.schemas.chat import ChatMessage


logger = logging.getLogger(__name__)
TokenCounter = Callable[[list[ChatMessage]], Awaitable[int | None]]


class ContextWindowExceeded(Exception):
    def __init__(self, prompt_tokens: int):
        self.prompt_tokens = prompt_tokens
        super().__init__(
            "The required chat input does not fit in the model context window. "
            "Shorten your message or ask the operator to review the context settings."
        )


class TokenCounterUnavailable(Exception):
    pass


@dataclass(frozen=True)
class OptionalSystemContext:
    header: str
    lines: Sequence[str]


async def estimate_prompt_tokens(messages: list[ChatMessage]) -> int:
    # Budget one token per UTF-8 byte, plus room for roles, delimiters,
    # special tokens, and the assistant generation prefix.
    return 32 + sum(16 + len(message.content.encode("utf-8")) for message in messages)


class ContextService:
    def __init__(self, context_window: int, generation_budget: int):
        if not 0 < generation_budget < context_window:
            raise ValueError(
                "LLM_MAX_TOKENS must be positive and smaller than LLM_CONTEXT_WINDOW."
            )
        self.context_window = context_window
        self.generation_budget = generation_budget
        self.prompt_budget = context_window - generation_budget

    async def build(
        self,
        *,
        required_prefix: Sequence[ChatMessage],
        history: Sequence[ChatMessage],
        required_suffix: Sequence[ChatMessage],
        count_tokens: TokenCounter,
        optional_system_context: OptionalSystemContext | None = None,
    ) -> list[ChatMessage]:
        # Required sections are supplied by the caller so prompt assembly can
        # evolve independently of token counting and turn selection.
        counter = "provider"
        try:
            try:
                messages, prompt_tokens = await self._select(
                    required_prefix, history, required_suffix, count_tokens, optional_system_context
                )
            except TokenCounterUnavailable:
                counter = "estimate"
                messages, prompt_tokens = await self._select(
                    required_prefix, history, required_suffix, estimate_prompt_tokens,
                    optional_system_context,
                )
        except ContextWindowExceeded as exc:
            logger.info(
                "Chat context rejected counter=%s prompt_tokens=%d prompt_budget=%d "
                "context_window=%d generation_budget=%d history_messages=%d",
                counter, exc.prompt_tokens, self.prompt_budget,
                self.context_window, self.generation_budget, len(history),
            )
            raise

        included = len(messages) - len(required_prefix) - len(required_suffix)
        logger.info(
            "Chat context selected counter=%s prompt_tokens=%d prompt_budget=%d "
            "context_window=%d generation_budget=%d history_included=%d history_omitted=%d",
            counter, prompt_tokens, self.prompt_budget, self.context_window,
            self.generation_budget, included, len(history) - included,
        )
        return messages

    async def _select(
        self,
        prefix: Sequence[ChatMessage],
        history: Sequence[ChatMessage],
        suffix: Sequence[ChatMessage],
        count_tokens: TokenCounter,
        optional_system_context: OptionalSystemContext | None,
    ) -> tuple[list[ChatMessage], int]:
        selected = [*prefix, *suffix]
        selected_tokens = await count_tokens(selected)
        if selected_tokens is None:
            raise TokenCounterUnavailable
        if selected_tokens > self.prompt_budget:
            raise ContextWindowExceeded(selected_tokens)

        if optional_system_context is not None:
            prefix, selected_tokens = await self._add_system_context(
                prefix, suffix, selected_tokens, optional_system_context, count_tokens
            )
            selected = [*prefix, *suffix]

        # A user message and the assistant messages that follow it form one
        # unit. A leading assistant-only segment can occur in caller history.
        starts = [
            index for index in range(len(history) - 1, -1, -1)
            if index == 0 or history[index].role == "user"
        ]
        included = 0
        first_over_budget = None
        candidate_size = 1

        # Grow the recent suffix until it overflows, then bisect that range.
        # Each candidate is counted as a rendered prompt, including overhead.
        while included < len(starts):
            candidate = [*prefix, *history[starts[candidate_size - 1]:], *suffix]
            tokens = await count_tokens(candidate)
            if tokens is None:
                raise TokenCounterUnavailable
            if tokens <= self.prompt_budget:
                included = candidate_size
                selected, selected_tokens = candidate, tokens
            else:
                first_over_budget = candidate_size

            if first_over_budget is None:
                candidate_size = min(candidate_size * 2, len(starts))
            elif first_over_budget - included == 1:
                break
            else:
                candidate_size = (included + first_over_budget) // 2

        return selected, selected_tokens

    async def _add_system_context(
        self,
        prefix: Sequence[ChatMessage],
        suffix: Sequence[ChatMessage],
        required_tokens: int,
        context: OptionalSystemContext,
        count_tokens: TokenCounter,
    ) -> tuple[Sequence[ChatMessage], int]:
        # Optional data receives at most one eighth of the prompt budget and
        # never takes space from the required messages or generation reserve.
        allowance = min(256, self.prompt_budget // 8, self.prompt_budget - required_tokens)
        if allowance <= 0 or not context.lines:
            return prefix, required_tokens

        def prefix_with_data(lines: Sequence[str]) -> list[ChatMessage]:
            content = "\n".join([context.header, *lines, "", prefix[0].content])
            return [ChatMessage(role=prefix[0].role, content=content), *prefix[1:]]

        candidate = prefix_with_data(context.lines)
        tokens = await count_tokens([*candidate, *suffix])
        if tokens is None:
            raise TokenCounterUnavailable
        if tokens <= required_tokens + allowance:
            return candidate, tokens

        # When the whole section cannot fit, keep complete fields using the
        # conservative byte estimate and verify the assembled prompt again.
        bytes_left = allowance - len(context.header.encode("utf-8")) - 2
        lines = []
        for line in context.lines:
            size = len(line.encode("utf-8")) + 1
            if size <= bytes_left:
                bytes_left -= size
                lines.append(line)
        if lines:
            candidate = prefix_with_data(lines)
            tokens = await count_tokens([*candidate, *suffix])
            if tokens is None:
                raise TokenCounterUnavailable
            if tokens <= required_tokens + allowance:
                return candidate, tokens
        return prefix, required_tokens
