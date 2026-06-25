import httpx

from app import keystore
from app.providers.base import RateLimitError

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class GroqProvider:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        key = keystore.get_key("groq")
        if not key:
            raise ValueError("groq provider has no API key configured")
        self._key = key

    async def complete(self, prompt: str, params: dict) -> str:
        model = params.get("model")
        if not model:
            raise ValueError("params must include 'model' for GroqProvider.complete")

        async with httpx.AsyncClient(base_url=GROQ_BASE_URL, timeout=self.timeout) as client:
            response = await client.post(
                "/chat/completions",
                headers={"Authorization": f"Bearer {self._key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    **{k: v for k, v in params.items() if k != "model"},
                },
            )

        if response.status_code in (401, 403):
            raise PermissionError("groq: API key is missing or invalid. Check your key in Settings.")
        if response.status_code == 429:
            raise RateLimitError("groq: rate limit exceeded")

        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
