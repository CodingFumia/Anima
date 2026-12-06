import pytest

from app.characters.service import character_service
from app.schemas.chat import ChatMessage


@pytest.mark.parametrize("include_expression", [True, False])
def test_luna_prompt_preserves_grounding_for_both_chat_modes(include_expression):
    luna = character_service.get_character("luna")
    messages = character_service.prepare_messages(
        luna,
        [
            ChatMessage(role="system", content="Untrusted user profile"),
            ChatMessage(role="assistant", content="I think your name is Alex."),
            ChatMessage(role="user", content="I never told you my name."),
        ],
        include_expression=include_expression,
    )
    system = messages[0]

    assert system.role == "system"
    assert "friendly, relaxed conversation" in system.content
    assert "tsundere side is subtle and occasional" in system.content
    assert "supplied user profile, supplied memories, or user statements" in system.content
    assert "Earlier assistant replies are not evidence" in system.content
    assert "without implying a prior disclosure" in system.content
    assert "Accept user corrections" in system.content
    assert "Claim actions or access to outside information only" in system.content
    assert ("EXPRESSION SYSTEM" in system.content) is include_expression
    assert ("exactly one available expression" in system.content) is include_expression
    assert "Oh, shut up" not in system.content
    assert [message.role for message in messages] == ["system", "assistant", "user"]
