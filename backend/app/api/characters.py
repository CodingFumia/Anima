from fastapi import APIRouter, HTTPException

from app.characters.service import (
    character_service,
    CharacterNotFoundError
)
from app.schemas.character import CharacterResponse


router = APIRouter(
    prefix="/api/characters",
    tags=["Characters"]
)


@router.get(
    "/{character_id}",
    response_model=CharacterResponse
)
def get_character(character_id: str):

    try:
        character = character_service.get_character(
            character_id
        )

        return CharacterResponse(
            id=character.id,
            name=character.name,
            description=character.description,
            default_expression=character.default_expression,
            expressions=character.expressions
        )

    except CharacterNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Character not found."
        ) from exc