from app.providers.base import Provider
from app.providers.ollama import OllamaProvider

_PROVIDERS = {"ollama"}


def get_provider(name: str) -> Provider:
    if name == "ollama":
        return OllamaProvider()
    raise ValueError(f"unknown provider: {name}")


def list_provider_names() -> list[str]:
    return sorted(_PROVIDERS)


def provider_needs_key(name: str) -> bool:
    return name != "ollama"
