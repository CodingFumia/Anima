from pathlib import Path

from app.schemas.character import CharacterConfig
from app.schemas.chat import ChatMessage


CHARACTER_DIR = (
    Path(__file__).resolve().parents[2]
    / "config"
    / "characters"
)


class CharacterNotFoundError(Exception):
    pass


class CharacterService:

    def get_character(
        self,
        character_id: str
    ) -> CharacterConfig:

        if not character_id.isascii() or not (
            character_id.replace("-", "").replace("_", "").isalnum()
        ):
            raise CharacterNotFoundError(character_id)

        path = CHARACTER_DIR / f"{character_id}.json"

        if not path.is_file():
            raise CharacterNotFoundError(character_id)

        return CharacterConfig.model_validate_json(
            path.read_text(encoding="utf-8")
        )

    def build_system_prompt(
        self,
        character: CharacterConfig,
        include_expression: bool = True
    ) -> ChatMessage:

        personality = "\n".join(
            f"- {rule}"
            for rule in character.personality
        )

        behavior = "\n".join(
            f"- {rule}"
            for rule in character.behavior
        )

        expressions = "\n".join(
            f"- {name}: {expression.description}"
            for name, expression in character.expressions.items()
        )

        prompt = f"""
You are {character.name}.

CHARACTER DESCRIPTION:
{character.description}

PERSONALITY:
{personality}

BEHAVIOR:
{behavior}
"""

        if include_expression:
            prompt += f"""

EXPRESSION SYSTEM:

Available facial expressions:

{expressions}

Start every response with exactly one expression
name inside square brackets.

Examples:

[happy]
That's actually pretty impressive!

[embarrassed]
H-Huh?! Don't tease me like that!

[annoyed]
Oh, shut up. You're so annoying sometimes.

[idle]
So, what are you doing today?

Choose the expression that best matches your
emotional reaction.

The expression marker must appear before any dialogue.
Use only one expression marker per response.
Use only available expression names.
Never explain the expression marker.
Do not wrap your response in a code block.
"""

        prompt += "\n/no_think"

        return ChatMessage(
            role="system",
            content=prompt.strip()
        )

    def prepare_messages(
        self,
        character: CharacterConfig,
        messages: list[ChatMessage],
        include_expression: bool = True
    ) -> list[ChatMessage]:

        conversation = [
            message
            for message in messages
            if message.role in ("user", "assistant")
        ]

        return [
            self.build_system_prompt(
                character,
                include_expression
            ),
            *conversation
        ]


character_service = CharacterService()