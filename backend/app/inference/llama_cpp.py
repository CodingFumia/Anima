import httpx

from app.core.config import settings
from app.inference.base import InferenceProvider, InferenceError
from app.schemas.chat import ChatMessage, ChatResponse
import json
from typing import AsyncIterator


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
    async def stream_chat(
        self,
        messages: list[ChatMessage]
    ) -> AsyncIterator[str]:

        payload = {
            "model": settings.LLM_MODEL,
            "messages": [
                message.model_dump()
                for message in messages
            ],
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "stream": True
        }

        try:
            async with httpx.AsyncClient(
                timeout=settings.LLM_TIMEOUT
            ) as client:

                async with client.stream(
                    "POST",
                    f"{settings.LLM_BASE_URL}/chat/completions",
                    json=payload
                ) as response:

                    response.raise_for_status()

                    async for line in response.aiter_lines():

                        if not line.startswith("data:"):
                            continue

                        raw = line[5:].strip()

                        if raw == "[DONE]":
                            return

                        data = json.loads(raw)

                        if data.get("error"):
                            raise InferenceError(
                                "Model generation failed."
                            )

                        choices = data.get("choices", [])

                        if not choices:
                            continue

                        delta = choices[0].get("delta", {})
                        content = delta.get("content")

                        if isinstance(content, str) and content:
                            yield content

                    raise InferenceError(
                        "Inference stream ended unexpectedly."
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
                "Connection to inference server failed."
            ) from exc

        except (ValueError, KeyError, TypeError) as exc:
            raise InferenceError(
                "Invalid inference response."
            ) from exc