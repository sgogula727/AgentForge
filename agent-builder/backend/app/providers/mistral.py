from time import perf_counter
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.config import Settings, get_settings
from app.providers.base import (
    ModelProvider,
    ProviderAuthenticationError,
    ProviderInvalidResponseError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderResult,
    ProviderTimeoutError,
    TokenUsage,
)

MISTRAL_CHAT_URL = "https://api.mistral.ai/v1/chat/completions"


class MistralMessage(BaseModel):
    content: str

    model_config = ConfigDict(extra="ignore")


class MistralChoice(BaseModel):
    message: MistralMessage
    finish_reason: str | None = None

    model_config = ConfigDict(extra="ignore")


class MistralUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    model_config = ConfigDict(extra="ignore")


class MistralResponse(BaseModel):
    model: str
    choices: list[MistralChoice] = Field(min_length=1)
    usage: MistralUsage | None = None

    model_config = ConfigDict(extra="ignore")


class MistralProvider(ModelProvider):
    def __init__(
        self,
        settings: Settings | None = None,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 30,
    ) -> None:
        provider_settings = settings or get_settings()
        self._api_key = provider_settings.mistral_api_key.get_secret_value()
        self._default_model = provider_settings.mistral_model
        self._client = client
        self._timeout = httpx.Timeout(timeout_seconds)

    async def generate(
        self,
        messages: list[dict[str, str]],
        config: dict[str, Any],
    ) -> ProviderResult:
        if not self._api_key:
            raise ProviderAuthenticationError("Mistral API key is not configured")

        model = config.get("model") or self._default_model
        if not isinstance(model, str) or not model.strip():
            raise ProviderRequestError("Mistral model is not configured")

        self._validate_messages(messages)
        payload = {
            "model": model,
            "messages": messages,
            "temperature": config.get("temperature", 0.2),
            "max_tokens": config.get("maxTokens", 500),
        }
        started_at = perf_counter()
        try:
            response = await self._post(payload)
        except httpx.TimeoutException as error:
            raise ProviderTimeoutError("Mistral request timed out") from error
        except httpx.RequestError as error:
            raise ProviderRequestError("Mistral request failed") from error
        latency_ms = round((perf_counter() - started_at) * 1000)

        if response.status_code in {401, 403}:
            raise ProviderAuthenticationError("Mistral authentication failed")
        if response.status_code == 429:
            raise ProviderRateLimitError("Mistral rate limit exceeded")
        if response.is_error:
            raise ProviderRequestError(
                f"Mistral request failed with status {response.status_code}"
            )

        parsed = self._parse_response(response)
        return {
            "content": parsed.choices[0].message.content,
            "model": parsed.model,
            "latency_ms": latency_ms,
            "usage": self._normalize_usage(parsed.usage),
            "finish_reason": parsed.choices[0].finish_reason,
        }

    async def _post(self, payload: dict[str, Any]) -> httpx.Response:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        if self._client is not None:
            return await self._client.post(
                MISTRAL_CHAT_URL,
                headers=headers,
                json=payload,
                timeout=self._timeout,
            )
        async with httpx.AsyncClient() as client:
            return await client.post(
                MISTRAL_CHAT_URL,
                headers=headers,
                json=payload,
                timeout=self._timeout,
            )

    @staticmethod
    def _validate_messages(messages: list[dict[str, str]]) -> None:
        if not messages:
            raise ProviderRequestError("At least one message is required")
        for message in messages:
            if message.get("role") not in {"system", "user", "assistant"}:
                raise ProviderRequestError("Message role is not supported")
            if not message.get("content"):
                raise ProviderRequestError("Message content is required")

    @staticmethod
    def _parse_response(response: httpx.Response) -> MistralResponse:
        try:
            return MistralResponse.model_validate(response.json())
        except (ValueError, ValidationError) as error:
            raise ProviderInvalidResponseError(
                "Mistral returned an invalid response"
            ) from error

    @staticmethod
    def _normalize_usage(usage: MistralUsage | None) -> TokenUsage | None:
        if usage is None:
            return None
        return {
            "input_tokens": usage.prompt_tokens,
            "output_tokens": usage.completion_tokens,
            "total_tokens": usage.total_tokens,
        }
