from abc import ABC, abstractmethod
from typing import AsyncIterator


from app.schemas.chat import ChatMessage, ChatResponse


class InferenceError(Exception):
    pass


class InferenceProvider(ABC):

    async def count_prompt_tokens(self, messages: list[ChatMessage]) -> int | None:
        """Return the rendered prompt token count, or None if unavailable."""
        return None

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage]
    ) -> ChatResponse:
        pass

    @abstractmethod
    def stream_chat(
        self,
        messages: list[ChatMessage]
    ) -> AsyncIterator[str]:
        pass
