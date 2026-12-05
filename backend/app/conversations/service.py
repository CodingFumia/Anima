from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import (
    Conversation,
    Message,
    utc_now
)


class ConversationNotFoundError(Exception):
    pass


class ConversationService:

    def create(
        self,
        db: Session,
        character_id: str,
        title: str = "New conversation"
    ) -> Conversation:

        conversation = Conversation(
            character_id=character_id,
            title=title
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return conversation

    def get(
        self,
        db: Session,
        conversation_id: str
    ) -> Conversation:

        statement = (
            select(Conversation)
            .where(
                Conversation.id == conversation_id
            )
            .options(
                selectinload(Conversation.messages)
            )
        )

        conversation = db.scalar(statement)

        if conversation is None:
            raise ConversationNotFoundError(
                conversation_id
            )

        return conversation

    def list(
        self,
        db: Session,
        character_id: str | None = None
    ) -> list[Conversation]:

        statement = select(Conversation)

        if character_id is not None:
            statement = statement.where(
                Conversation.character_id == character_id
            )

        statement = statement.order_by(
            Conversation.updated_at.desc()
        )

        return list(
            db.scalars(statement).all()
        )

    def rename(
        self,
        db: Session,
        conversation_id: str,
        title: str
    ) -> Conversation:

        conversation = self.get(
            db,
            conversation_id
        )

        conversation.title = title
        conversation.updated_at = utc_now()

        db.commit()

        return conversation

    def delete(
        self,
        db: Session,
        conversation_id: str
    ) -> None:

        conversation = self.get(
            db,
            conversation_id
        )

        db.delete(conversation)
        db.commit()

    def add_exchange(
        self,
        db: Session,
        conversation_id: str,
        user_content: str,
        assistant_content: str,
        expression: str | None = None
    ) -> tuple[Message, Message]:

        conversation = self.get(
            db,
            conversation_id
        )

        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=user_content
        )

        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_content,
            expression=expression
        )

        if not conversation.messages:
            if conversation.title == "New conversation":
                conversation.title = (
                    user_content[:60].strip()
                    or "New conversation"
                )

        conversation.updated_at = utc_now()

        db.add_all([
            user_message,
            assistant_message
        ])

        db.commit()

        return user_message, assistant_message


conversation_service = ConversationService()