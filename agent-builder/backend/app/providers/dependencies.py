from app.providers.base import ModelProvider
from app.providers.mistral import MistralProvider


def get_model_provider() -> ModelProvider:
    return MistralProvider()
