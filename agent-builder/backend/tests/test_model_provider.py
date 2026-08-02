import asyncio
import inspect
from typing import Any

from app.providers import ModelProvider, ProviderResult


class ExampleProvider(ModelProvider):
    async def generate(
        self,
        messages: list[dict[str, str]],
        config: dict[str, Any],
    ) -> ProviderResult:
        return {
            "content": messages[-1]["content"],
            "model": str(config["model"]),
            "latency_ms": 12,
            "usage": {
                "input_tokens": 2,
                "output_tokens": 3,
                "total_tokens": 5,
            },
            "finish_reason": "stop",
        }


def test_model_provider_is_abstract() -> None:
    assert inspect.isabstract(ModelProvider)


def test_provider_returns_normalized_result() -> None:
    provider = ExampleProvider()

    result = asyncio.run(
        provider.generate(
            [{"role": "user", "content": "Hello"}],
            {"model": "configured-model"},
        )
    )

    assert result == {
        "content": "Hello",
        "model": "configured-model",
        "latency_ms": 12,
        "usage": {
            "input_tokens": 2,
            "output_tokens": 3,
            "total_tokens": 5,
        },
        "finish_reason": "stop",
    }
