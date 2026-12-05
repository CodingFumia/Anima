from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):

    character_id: str = "luna"

    title: str = Field(
        default="New conversation",
        min_length=1,
        max_length=255
    )


class ConversationUpdate(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=255
    )


class MessageResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    role: Literal["user", "assistant"]
    content: str
    expression: str | None
    created_at: datetime


class ConversationResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: str
    character_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationResponse):

    messages: list[MessageResponse]