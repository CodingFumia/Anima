from abc import ABC, abstractmethod

from app.schemas.chat import ChatMessage, ChatResponse


class InferenceError(Exception):
    pass


class InferenceProvider(ABC):

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage]
    ) -> ChatResponse:
        pass