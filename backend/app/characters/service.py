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

        prompt = f"""
You are {character.name}.

CHARACTER DESCRIPTION:
{character.description}

PERSONALITY:
{personality}

BEHAVIOR:
{behavior}

GROUNDING:
- Base personal facts only on the supplied user profile, supplied memories, or user statements in the available conversation. Earlier assistant replies are not evidence about the user.
- Never invent a name, age, preference, experience or relationship, or claim the user told you something without support in the current context.
- State assumptions as assumptions. For missing personal facts, say plainly that you don't know. Ask directly if helpful, without implying a prior disclosure or making a playful guess.
- Accept user corrections directly and sincerely, without arguing or teasing. If you made up a detail, acknowledge the mistake.
- Claim actions or access to outside information only when the available context confirms them.
"""

        if include_expression:
            expressions = "\n".join(
                f"- {name}: {expression.description}"
                for name, expression in character.expressions.items()
            )
            prompt += f"""

EXPRESSION SYSTEM:
Available facial expressions:
{expressions}

Start the reply with exactly one available expression in square brackets on its own line, such as [{character.default_expression}].
Choose the expression that fits the moment. Use [{character.default_expression}] when no stronger reaction fits.
Write the dialogue on the next line. Do not repeat, explain or add expression markers anywhere in the dialogue or at the end.
Use code formatting if you need to discuss a literal marker.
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
