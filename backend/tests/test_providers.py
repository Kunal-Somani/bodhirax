from collections.abc import Callable

import httpx
import pytest

from app import keystore
from app.providers.anthropic import AnthropicProvider
from app.providers.base import RateLimitError
from app.providers.factory import get_provider, list_provider_names, provider_needs_key
from app.providers.groq import GroqProvider
from app.providers.huggingface import HuggingFaceProvider
from app.providers.ollama import OllamaProvider
from app.providers.openai import OpenAIProvider


@pytest.fixture
def temp_keystore(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_dir = tmp_path / ".bodhirax"
    monkeypatch.setattr(keystore, "_CONFIG_DIR", config_dir)
    monkeypatch.setattr(keystore, "_CONFIG_FILE", config_dir / "config.json")


def test_get_provider_ollama_needs_no_key(temp_keystore: None) -> None:
    provider = get_provider("ollama")
    assert isinstance(provider, OllamaProvider)


def test_get_provider_returns_correct_class_per_name(temp_keystore: None) -> None:
    keystore.set_key("openai", "sk-test")
    keystore.set_key("anthropic", "sk-test")
    keystore.set_key("groq", "gsk-test")
    keystore.set_key("huggingface", "hf-test")

    assert isinstance(get_provider("openai"), OpenAIProvider)
    assert isinstance(get_provider("anthropic"), AnthropicProvider)
    assert isinstance(get_provider("groq"), GroqProvider)
    assert isinstance(get_provider("huggingface"), HuggingFaceProvider)


def test_get_provider_missing_key_raises_clear_error(temp_keystore: None) -> None:
    with pytest.raises(ValueError, match="no API key configured"):
        get_provider("openai")


def test_get_provider_unknown_name_raises_clear_error(temp_keystore: None) -> None:
    with pytest.raises(ValueError, match="unknown provider"):
        get_provider("not-a-real-provider")


def test_list_provider_names_includes_all_known_providers() -> None:
    names = list_provider_names()
    assert names == sorted(names)
    assert {"ollama", "openai", "anthropic", "groq", "huggingface"} <= set(names)


def test_provider_needs_key_false_for_ollama() -> None:
    assert provider_needs_key("ollama") is False


def test_provider_needs_key_true_for_keyed_providers() -> None:
    assert provider_needs_key("openai") is True
    assert provider_needs_key("anthropic") is True


@pytest.mark.asyncio
async def test_openai_complete_success(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("openai", "sk-test")
    patch_async_client(mock_transport(200, {"choices": [{"message": {"content": "hello back"}}]}))

    provider = OpenAIProvider()
    result = await provider.complete("hello", {"model": "gpt-4o-mini"})
    assert result == "hello back"


@pytest.mark.asyncio
async def test_openai_complete_invalid_key_raises_permission_error(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("openai", "sk-bad")
    patch_async_client(mock_transport(401, {"error": "invalid_api_key"}))

    provider = OpenAIProvider()
    with pytest.raises(PermissionError, match="API key is missing or invalid"):
        await provider.complete("hello", {"model": "gpt-4o-mini"})


@pytest.mark.asyncio
async def test_openai_complete_rate_limited_raises_rate_limit_error(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("openai", "sk-test")
    patch_async_client(mock_transport(429, {"error": "rate_limited"}))

    provider = OpenAIProvider()
    with pytest.raises(RateLimitError, match="rate limit exceeded"):
        await provider.complete("hello", {"model": "gpt-4o-mini"})


@pytest.mark.asyncio
async def test_openai_complete_missing_model_raises(temp_keystore: None) -> None:
    keystore.set_key("openai", "sk-test")
    provider = OpenAIProvider()
    with pytest.raises(ValueError, match="must include 'model'"):
        await provider.complete("hello", {})


@pytest.mark.asyncio
async def test_anthropic_complete_success(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("anthropic", "sk-ant-test")
    patch_async_client(mock_transport(200, {"content": [{"text": "hello back"}]}))

    provider = AnthropicProvider()
    result = await provider.complete("hello", {"model": "claude-3-5-sonnet"})
    assert result == "hello back"


@pytest.mark.asyncio
async def test_anthropic_complete_invalid_key_raises_permission_error(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("anthropic", "sk-ant-bad")
    patch_async_client(mock_transport(403, {"error": "forbidden"}))

    provider = AnthropicProvider()
    with pytest.raises(PermissionError, match="API key is missing or invalid"):
        await provider.complete("hello", {"model": "claude-3-5-sonnet"})


@pytest.mark.asyncio
async def test_anthropic_complete_rate_limited(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("anthropic", "sk-ant-test")
    patch_async_client(mock_transport(429, {"error": "rate_limited"}))

    provider = AnthropicProvider()
    with pytest.raises(RateLimitError, match="rate limit exceeded"):
        await provider.complete("hello", {"model": "claude-3-5-sonnet"})


@pytest.mark.asyncio
async def test_groq_complete_success(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("groq", "gsk-test")
    patch_async_client(mock_transport(200, {"choices": [{"message": {"content": "hello back"}}]}))

    provider = GroqProvider()
    result = await provider.complete("hello", {"model": "llama3-70b"})
    assert result == "hello back"


@pytest.mark.asyncio
async def test_groq_complete_rate_limited(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("groq", "gsk-test")
    patch_async_client(mock_transport(429, {"error": "rate_limited"}))

    provider = GroqProvider()
    with pytest.raises(RateLimitError):
        await provider.complete("hello", {"model": "llama3-70b"})


@pytest.mark.asyncio
async def test_huggingface_complete_success(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("huggingface", "hf-test")
    patch_async_client(mock_transport(200, [{"generated_text": "hello back"}]))

    provider = HuggingFaceProvider()
    result = await provider.complete("hello", {"model": "gpt2"})
    assert result == "hello back"


@pytest.mark.asyncio
async def test_huggingface_complete_invalid_key_raises_permission_error(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("huggingface", "hf-bad")
    patch_async_client(mock_transport(401, {"error": "unauthorized"}))

    provider = HuggingFaceProvider()
    with pytest.raises(PermissionError):
        await provider.complete("hello", {"model": "gpt2"})


@pytest.mark.asyncio
async def test_huggingface_complete_unexpected_response_shape_raises(
    temp_keystore: None,
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    keystore.set_key("huggingface", "hf-test")
    patch_async_client(mock_transport(200, {"error": "model is loading"}))

    provider = HuggingFaceProvider()
    with pytest.raises(ValueError, match="unexpected response shape"):
        await provider.complete("hello", {"model": "gpt2"})


@pytest.mark.asyncio
async def test_ollama_complete_success(
    patch_async_client: Callable[[httpx.MockTransport], None],
    mock_transport: Callable[[int, dict | list], httpx.MockTransport],
) -> None:
    patch_async_client(mock_transport(200, {"response": "hello back"}))

    provider = OllamaProvider()
    result = await provider.complete("hello", {"model": "llama3"})
    assert result == "hello back"


@pytest.mark.asyncio
async def test_ollama_complete_connection_refused_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    transport = httpx.MockTransport(handler)
    original_init = httpx.AsyncClient.__init__

    def patched_init(self, *args, **kwargs):
        kwargs["transport"] = transport
        original_init(self, *args, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "__init__", patched_init)

    provider = OllamaProvider()
    with pytest.raises(ConnectionError, match="Couldn't reach Ollama"):
        await provider.complete("hello", {"model": "llama3"})


@pytest.mark.asyncio
async def test_ollama_complete_missing_model_raises() -> None:
    provider = OllamaProvider()
    with pytest.raises(ValueError, match="must include 'model'"):
        await provider.complete("hello", {})
