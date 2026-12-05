from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)

from sqlalchemy.orm import Session

from app.database.session import get_db

from app.characters.service import (
    character_service,
    CharacterNotFoundError
)

from app.conversations.service import (
    conversation_service,
    ConversationNotFoundError
)

from app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationDetail
)


router = APIRouter(
    prefix="/api/conversations",
    tags=["Conversations"]
)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=201
)
def create_conversation(
    request: ConversationCreate,
    db: Session = Depends(get_db)
):

    try:
        character_service.get_character(
            request.character_id
        )

    except CharacterNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Character not found."
        ) from exc

    return conversation_service.create(
        db,
        request.character_id,
        request.title
    )


@router.get(
    "",
    response_model=list[ConversationResponse]
)
def list_conversations(
    character_id: str | None = None,
    db: Session = Depends(get_db)
):

    return conversation_service.list(
        db,
        character_id
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetail
)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db)
):

    try:
        return conversation_service.get(
            db,
            conversation_id
        )

    except ConversationNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        ) from exc


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse
)
def rename_conversation(
    conversation_id: str,
    request: ConversationUpdate,
    db: Session = Depends(get_db)
):

    try:
        return conversation_service.rename(
            db,
            conversation_id,
            request.title
        )

    except ConversationNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        ) from exc


@router.delete(
    "/{conversation_id}",
    status_code=204
)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db)
):

    try:
        conversation_service.delete(
            db,
            conversation_id
        )

        return Response(status_code=204)

    except ConversationNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        ) from exc