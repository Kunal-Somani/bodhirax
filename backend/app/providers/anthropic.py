import httpx

from app import keystore
from app.providers.base import RateLimitError

ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
ANTHROPIC_VERSION = "2023-06-01"


class AnthropicProvider:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        key = keystore.get_key("anthropic")
        if not key:
            raise ValueError("anthropic provider has no API key configured")
        self._key = key

    async def complete(self, prompt: str, params: dict) -> str:
        model = params.get("model")
        if not model:
            raise ValueError("params must include 'model' for AnthropicProvider.complete")

        max_tokens = params.get("max_tokens", 1024)

        async with httpx.AsyncClient(base_url=ANTHROPIC_BASE_URL, timeout=self.timeout) as client:
            response = await client.post(
                "/messages",
                headers={
                    "x-api-key": self._key,
                    "anthropic-version": ANTHROPIC_VERSION,
                },
                json={
                    "model": model,
                    "max_tokens": max_tokens,
                    "messages": [{"role": "user", "content": prompt}],
                    **{k: v for k, v in params.items() if k not in ("model", "max_tokens")},
                },
            )

        if response.status_code in (401, 403):
            raise PermissionError("anthropic: API key is missing or invalid. Check your key in Settings.")
        if response.status_code == 429:
            raise RateLimitError("anthropic: rate limit exceeded")

        response.raise_for_status()
        return response.json()["content"][0]["text"]
