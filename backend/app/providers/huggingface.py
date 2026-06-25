import httpx

from app import keystore
from app.providers.base import RateLimitError

# Targets the classic HF Inference API, text-generation task only.
# Chat-tuned models (router.huggingface.co or chat-completions-shaped responses)
# are not supported — that's a known gap, not an oversight.
HUGGINGFACE_BASE_URL = "https://api-inference.huggingface.co/models"


class HuggingFaceProvider:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        key = keystore.get_key("huggingface")
        if not key:
            raise ValueError("huggingface provider has no API key configured")
        self._key = key

    async def complete(self, prompt: str, params: dict) -> str:
        model = params.get("model")
        if not model:
            raise ValueError("params must include 'model' for HuggingFaceProvider.complete")

        async with httpx.AsyncClient(base_url=HUGGINGFACE_BASE_URL, timeout=self.timeout) as client:
            response = await client.post(
                f"/{model}",
                headers={"Authorization": f"Bearer {self._key}"},
                json={
                    "inputs": prompt,
                    "parameters": {k: v for k, v in params.items() if k != "model"},
                },
            )

        if response.status_code in (401, 403):
            raise PermissionError("huggingface: API key is missing or invalid. Check your key in Settings.")
        if response.status_code == 429:
            raise RateLimitError("huggingface: rate limit exceeded")

        response.raise_for_status()
        body = response.json()

        if (
            not isinstance(body, list)
            or not body
            or not isinstance(body[0], dict)
            or "generated_text" not in body[0]
        ):
            raise ValueError(
                f"huggingface: unexpected response shape, expected "
                f"[{{'generated_text': str}}] (classic text-generation API). "
                f"Got: {str(body)[:200]}"
            )

        return body[0]["generated_text"]
