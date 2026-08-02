from abc import ABC, abstractmethod
from typing import Any, NotRequired, TypedDict


class TokenUsage(TypedDict):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class ProviderResult(TypedDict):
    content: str
    model: str
    latency_ms: int
    usage: TokenUsage | None
    finish_reason: NotRequired[str | None]


class ModelProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: list[dict[str, str]],
        config: dict[str, Any],
    ) -> ProviderResult:
        raise NotImplementedError
