import json
from typing import AsyncIterator

import httpx

from app.core.config import settings
from app.inference.base import InferenceProvider, InferenceError
from app.schemas.chat import ChatMessage, ChatResponse


class LlamaCppProvider(InferenceProvider):

    def __init__(self):
        self._supports_chat_token_count = True

    @staticmethod
    def _chat_payload(messages: list[ChatMessage], *, stream: bool) -> dict:
        return {
            "model": settings.LLM_MODEL,
            "messages": [message.model_dump() for message in messages],
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
            "stream": stream,
        }

    async def count_prompt_tokens(self, messages: list[ChatMessage]) -> int | None:
        payload = self._chat_payload(messages, stream=False)
        base_url = settings.LLM_BASE_URL
        server_url = base_url.removesuffix("/v1")

        try:
            async with httpx.AsyncClient(timeout=min(settings.LLM_TIMEOUT, 2.0)) as client:
                if self._supports_chat_token_count:
                    response = await client.post(
                        f"{base_url}/chat/completions/input_tokens", json=payload
                    )
                    if response.status_code in (404, 405, 501):
                        self._supports_chat_token_count = False
                    else:
                        response.raise_for_status()
                        count = response.json()["input_tokens"]
                        if type(count) is int and count > 0:
                            return count
                        return None

                rendered = await client.post(f"{server_url}/apply-template", json=payload)
                rendered.raise_for_status()
                prompt = rendered.json()["prompt"]
                if not isinstance(prompt, str) or not prompt:
                    return None

                response = await client.post(
                    f"{server_url}/tokenize",
                    json={"content": prompt, "add_special": True, "parse_special": True},
                )
                response.raise_for_status()
                tokens = response.json()["tokens"]
                if isinstance(tokens, list) and tokens and all(type(token) is int for token in tokens):
                    return len(tokens)

        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return None

        return None

    async def chat(
        self,
        messages: list[ChatMessage]
    ) -> ChatResponse:

        payload = self._chat_payload(messages, stream=False)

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

        payload = self._chat_payload(messages, stream=True)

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
