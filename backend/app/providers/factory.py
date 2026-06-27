from collections.abc import Callable

from app import keystore
from app.providers.anthropic import AnthropicProvider
from app.providers.base import Provider
from app.providers.groq import GroqProvider
from app.providers.huggingface import HuggingFaceProvider
from app.providers.ollama import OllamaProvider
from app.providers.openai import OpenAIProvider

_KEYED_PROVIDERS: dict[str, Callable[[], Provider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "groq": GroqProvider,
    "huggingface": HuggingFaceProvider,
}

_PROVIDERS = {"ollama", *_KEYED_PROVIDERS}


def get_provider(name: str) -> Provider:
    if name == "ollama":
        return OllamaProvider()

    provider_cls = _KEYED_PROVIDERS.get(name)
    if provider_cls is None:
        raise ValueError(f"unknown provider: {name}")

    if not keystore.get_key(name):
        raise ValueError(f"{name}: no API key configured. Add one in Settings before using this provider.")
    return provider_cls()


def list_provider_names() -> list[str]:
    return sorted(_PROVIDERS)


def provider_needs_key(name: str) -> bool:
    return name != "ollama"
