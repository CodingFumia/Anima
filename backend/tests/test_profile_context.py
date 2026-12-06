import asyncio
import logging

from app.context import ContextService, estimate_prompt_tokens
from app.profiles.context import build_profile_context
from app.schemas.chat import ChatMessage
from app.schemas.profile import ProfileResponse


SYSTEM = ChatMessage(role="system", content="Character instructions.\n/no_think")


def build(profile, service, *, user=None, history=(), counter=estimate_prompt_tokens):
    return asyncio.run(service.build(
        required_prefix=[SYSTEM],
        required_suffix=[user or ChatMessage(role="user", content="Hello.")],
        history=history,
        count_tokens=counter,
        optional_system_context=build_profile_context(profile),
    ))


def test_empty_profile_preserves_the_original_character_prompt():
    messages = build(ProfileResponse(), ContextService(4096, 1024))
    assert messages[0] == SYSTEM


def test_large_profile_can_keep_short_fields_and_conversation_history(caplog):
    profile = ProfileResponse(display_name="Private Test Name", personal_description="x" * 500)
    history = [
        ChatMessage(role="user", content="Earlier question"),
        ChatMessage(role="assistant", content="Earlier answer"),
    ]
    service = ContextService(4096, 1024)
    with caplog.at_level(logging.INFO, logger="app.context"):
        messages = build(profile, service, history=history)

    assert 'Display name: "Private Test Name"' in messages[0].content
    assert "Personal description:" not in messages[0].content
    assert messages[0].content.endswith(SYSTEM.content)
    assert messages[1:-1] == history
    baseline = asyncio.run(estimate_prompt_tokens([SYSTEM, *messages[1:]]))
    total = asyncio.run(estimate_prompt_tokens(messages))
    assert 0 < total - baseline <= 256
    assert total + service.generation_budget <= service.context_window
    assert "Private Test Name" not in caplog.text


def test_optional_profile_is_omitted_when_required_input_uses_the_budget():
    user = ChatMessage(role="user", content="x" * 900)
    required = asyncio.run(estimate_prompt_tokens([SYSTEM, user]))
    service = ContextService(required + 100, 100)
    profile = ProfileResponse(preferred_nickname="Ada")

    assert build(profile, service, user=user) == [SYSTEM, user]


def test_tokenizer_failure_reapplies_the_cap_with_the_fallback():
    async def unavailable(_messages):
        return None

    service = ContextService(4096, 1024)
    profile = ProfileResponse(display_name="Ada", personal_description="界" * 500)
    messages = build(profile, service, counter=unavailable)

    assert 'Display name: "Ada"' in messages[0].content
    assert "Personal description:" not in messages[0].content
