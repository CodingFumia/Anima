import asyncio
import json

import httpx
import pytest

from app.inference import llama_cpp
from app.schemas.chat import ChatMessage


MESSAGES = [ChatMessage(role="user", content="Hello 🙂")]


def provider_with_transport(monkeypatch, handler):
    async_client = httpx.AsyncClient
    monkeypatch.setattr(llama_cpp.settings, "LLM_BASE_URL", "http://inference/local/v1")
    monkeypatch.setattr(
        llama_cpp.httpx, "AsyncClient",
        lambda **kwargs: async_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    return llama_cpp.LlamaCppProvider()


def test_native_chat_counter_uses_chat_completion_payload(monkeypatch):
    def handle(request):
        assert request.url.path == "/local/v1/chat/completions/input_tokens"
        body = json.loads(request.content)
        assert body["messages"] == [message.model_dump() for message in MESSAGES]
        assert body["max_tokens"] == llama_cpp.settings.LLM_MAX_TOKENS
        return httpx.Response(200, json={"input_tokens": 15})

    provider = provider_with_transport(monkeypatch, handle)
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) == 15


def test_older_llama_cpp_renders_then_tokenizes_with_special_tokens(monkeypatch):
    paths = []
    prompt = "<user>Hello 🙂</user><assistant>"

    def handle(request):
        paths.append(request.url.path)
        body = json.loads(request.content)
        if request.url.path.endswith("/input_tokens"):
            return httpx.Response(404)
        if request.url.path == "/local/apply-template":
            assert body["messages"] == [message.model_dump() for message in MESSAGES]
            return httpx.Response(200, json={"prompt": prompt})
        assert request.url.path == "/local/tokenize"
        assert body == {"content": prompt, "add_special": True, "parse_special": True}
        return httpx.Response(200, json={"tokens": [1, 2, 3]})

    provider = provider_with_transport(monkeypatch, handle)
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) == 3
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) == 3
    assert paths == [
        "/local/v1/chat/completions/input_tokens",
        "/local/apply-template", "/local/tokenize",
        "/local/apply-template", "/local/tokenize",
    ]


@pytest.mark.parametrize("response", [{"input_tokens": True}, {"input_tokens": -1}, []])
def test_invalid_counter_response_falls_back(monkeypatch, response):
    provider = provider_with_transport(
        monkeypatch, lambda request: httpx.Response(200, json=response)
    )
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) is None


def test_missing_template_endpoint_falls_back(monkeypatch):
    provider = provider_with_transport(monkeypatch, lambda request: httpx.Response(404))
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) is None


def test_counter_timeout_falls_back(monkeypatch):
    def handle(request):
        raise httpx.ReadTimeout("test timeout")

    provider = provider_with_transport(monkeypatch, handle)
    assert asyncio.run(provider.count_prompt_tokens(MESSAGES)) is None
