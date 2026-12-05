from typing import Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    character_id: str = "luna"
    messages: list[ChatMessage] = Field(min_length=1)


class ChatResponse(BaseModel):
    message: ChatMessage
    model: str

class ConversationChatRequest(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=8000
    )