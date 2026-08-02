import asyncio
import json
from typing import Any

import httpx
import pytest
from pytest import MonkeyPatch

from app.config import get_settings
from app.providers import (
    MistralProvider,
    ProviderAuthenticationError,
    ProviderInvalidResponseError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderResult,
    ProviderTimeoutError,
)


def configure_provider(
    monkeypatch: MonkeyPatch, client: httpx.AsyncClient
) -> MistralProvider:
    monkeypatch.setenv("MISTRAL_API_KEY", "test-placeholder-key")
    monkeypatch.setenv("MISTRAL_MODEL", "default-test-model")
    get_settings.cache_clear()
    provider = MistralProvider(client=client)
    get_settings.cache_clear()
    return provider


def run_generate(
    provider: MistralProvider,
    config: dict[str, Any] | None = None,
) -> ProviderResult:
    return asyncio.run(
        provider.generate(
            [
                {"role": "system", "content": "Answer briefly"},
                {"role": "user", "content": "Hello"},
            ],
            config or {},
        )
    )


def test_normalizes_mistral_response(monkeypatch: MonkeyPatch) -> None:
    captured_payload: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_payload.update(json.loads(request.content))
        assert request.url == "https://api.mistral.ai/v1/chat/completions"
        assert request.headers["Authorization"].startswith("Bearer ")
        return httpx.Response(
            200,
            json={
                "model": "response-model",
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Hi"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 4,
                    "completion_tokens": 2,
                    "total_tokens": 6,
                },
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = configure_provider(monkeypatch, client)

    try:
        result = run_generate(
            provider,
            {"model": "request-model", "temperature": 0.4, "maxTokens": 200},
        )
    finally:
        asyncio.run(client.aclose())

    assert captured_payload == {
        "model": "request-model",
        "messages": [
            {"role": "system", "content": "Answer briefly"},
            {"role": "user", "content": "Hello"},
        ],
        "temperature": 0.4,
        "max_tokens": 200,
    }
    assert result["content"] == "Hi"
    assert result["model"] == "response-model"
    assert result["usage"] == {
        "input_tokens": 4,
        "output_tokens": 2,
        "total_tokens": 6,
    }
    assert result["finish_reason"] == "stop"
    assert isinstance(result["latency_ms"], int)
    assert result["latency_ms"] >= 0


def test_uses_default_model_and_allows_missing_usage(monkeypatch: MonkeyPatch) -> None:
    captured_model = ""

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_model
        captured_model = str(json.loads(request.content)["model"])
        return httpx.Response(
            200,
            json={
                "model": "default-test-model",
                "choices": [{"message": {"content": "Hi"}}],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = configure_provider(monkeypatch, client)

    try:
        result = run_generate(provider)
    finally:
        asyncio.run(client.aclose())

    assert captured_model == "default-test-model"
    assert result["usage"] is None


@pytest.mark.parametrize(
    ("status_code", "error_type"),
    [
        (401, ProviderAuthenticationError),
        (403, ProviderAuthenticationError),
        (429, ProviderRateLimitError),
        (500, ProviderRequestError),
    ],
)
def test_normalizes_http_failures(
    monkeypatch: MonkeyPatch,
    status_code: int,
    error_type: type[Exception],
) -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(status_code, json={"detail": "failure"})
    )
    client = httpx.AsyncClient(transport=transport)
    provider = configure_provider(monkeypatch, client)

    try:
        with pytest.raises(error_type):
            run_generate(provider)
    finally:
        asyncio.run(client.aclose())


def test_normalizes_timeout(monkeypatch: MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("request timed out", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = configure_provider(monkeypatch, client)

    try:
        with pytest.raises(ProviderTimeoutError):
            run_generate(provider)
    finally:
        asyncio.run(client.aclose())


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, content=b"not-json"),
        httpx.Response(200, json={"model": "test-model", "choices": []}),
        httpx.Response(
            200,
            json={
                "model": "test-model",
                "choices": [{"message": {"content": None}}],
            },
        ),
    ],
)
def test_rejects_invalid_responses(
    monkeypatch: MonkeyPatch,
    response: httpx.Response,
) -> None:
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: response))
    provider = configure_provider(monkeypatch, client)

    try:
        with pytest.raises(ProviderInvalidResponseError):
            run_generate(provider)
    finally:
        asyncio.run(client.aclose())


def test_requires_api_key(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setenv("MISTRAL_MODEL", "default-test-model")
    get_settings.cache_clear()
    provider = MistralProvider()
    get_settings.cache_clear()

    with pytest.raises(ProviderAuthenticationError):
        run_generate(provider)
