import httpx

from app.core.config import settings
from app.inference.base import InferenceProvider, InferenceError
from app.schemas.chat import ChatMessage, ChatResponse


class LlamaCppProvider(InferenceProvider):

    async def chat(
        self,
        messages: list[ChatMessage]
    ) -> ChatResponse:

        payload = {
            "model": settings.LLM_MODEL,
            "messages": [
                message.model_dump()
                for message in messages
            ],
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "stream": False
        }

        try:
            async with httpx.AsyncClient(
                timeout=settings.LLM_TIMEOUT
            ) as client:

                response = await client.post(
                    f"{settings.LLM_BASE_URL}/chat/completions",
                    json=payload
                )

                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                raise InferenceError(
                    "The model returned no final response."
                )

            return ChatResponse(
                message=ChatMessage(
                    role="assistant",
                    content=content
                ),
                model=data.get("model", settings.LLM_MODEL)
            )

        except httpx.TimeoutException as exc:
            raise InferenceError(
                "The inference server timed out."
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise InferenceError(
                f"Inference server returned HTTP "
                f"{exc.response.status_code}."
            ) from exc

        except httpx.RequestError as exc:
            raise InferenceError(
                "Could not connect to the inference server."
            ) from exc

        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise InferenceError(
                "Invalid response from the inference server."
            ) from exc