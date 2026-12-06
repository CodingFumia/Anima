import asyncio
import logging

import pytest

from app.context import ContextService, ContextWindowExceeded
from app.schemas.chat import ChatMessage


SYSTEM = ChatMessage(role="system", content="identity")
LATEST = ChatMessage(role="user", content="latest")


def exchange(number):
    return [
        ChatMessage(role="user", content=f"question {number}"),
        ChatMessage(role="assistant", content=f"reply {number}"),
    ]


def build(service, history, counter):
    return asyncio.run(service.build(
        required_prefix=[SYSTEM],
        history=history,
        required_suffix=[LATEST],
        count_tokens=counter,
    ))


async def framed_count(messages):
    return 3 + 5 * len(messages)


def test_exact_fit_preserves_full_history_in_order():
    history = exchange(1) + exchange(2)
    service = ContextService(context_window=43, generation_budget=10)

    assert build(service, history, framed_count) == [SYSTEM, *history, LATEST]


def test_one_token_overflow_drops_the_oldest_whole_exchange(caplog):
    history = exchange(1) + exchange(2)
    service = ContextService(context_window=42, generation_budget=10)

    with caplog.at_level(logging.INFO, logger="app.context"):
        assert build(service, history, framed_count) == [SYSTEM, *exchange(2), LATEST]

    assert "prompt_tokens=23" in caplog.text
    assert "generation_budget=10" in caplog.text
    assert "history_included=2 history_omitted=2" in caplog.text
    assert all(message.content not in caplog.text for message in history + [SYSTEM, LATEST])


def test_search_checks_between_doubling_boundaries():
    history = [message for number in range(10) for message in exchange(number)]
    service = ContextService(context_window=53, generation_budget=10)

    assert build(service, history, framed_count) == [SYSTEM, *history[-6:], LATEST]


def test_oversized_newest_exchange_keeps_a_contiguous_suffix():
    history = exchange(1) + exchange(2)

    async def count(messages):
        return (await framed_count(messages)) + 100 * (history[-1] in messages)

    service = ContextService(context_window=43, generation_budget=10)

    assert build(service, history, count) == [SYSTEM, LATEST]


def test_oversized_required_messages_are_rejected_without_counting_history():
    service = ContextService(context_window=22, generation_budget=10)
    candidates = []

    async def count(messages):
        candidates.append(messages)
        return await framed_count(messages)

    with pytest.raises(ContextWindowExceeded, match="Shorten your message") as error:
        build(service, exchange(1), count)

    assert error.value.prompt_tokens == 13
    assert candidates == [[SYSTEM, LATEST]]


def test_fallback_counts_utf8_bytes_and_template_headroom(caplog):
    history = [
        ChatMessage(role="user", content="界🙂"),
        ChatMessage(role="assistant", content="**ok**"),
    ]

    async def unavailable(_messages):
        return None

    with caplog.at_level(logging.INFO, logger="app.context"):
        service = ContextService(context_window=131, generation_budget=10)
        assert build(service, history, unavailable) == [SYSTEM, LATEST]

    assert "counter=estimate prompt_tokens=78" in caplog.text


def test_tokenizer_failure_mid_search_rechecks_required_messages_with_fallback():
    async def count(messages):
        return 12 if len(messages) == 2 else None

    service = ContextService(context_window=87, generation_budget=10)

    with pytest.raises(ContextWindowExceeded) as error:
        build(service, exchange(1), count)
    assert error.value.prompt_tokens == 78


@pytest.mark.parametrize("window,reserve", [(0, 0), (4096, 0), (4096, -1), (1024, 1024)])
def test_invalid_context_settings_are_rejected(window, reserve):
    with pytest.raises(ValueError, match="LLM_MAX_TOKENS"):
        ContextService(window, reserve)
