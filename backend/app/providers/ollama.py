import httpx

OLLAMA_BASE_URL = "http://localhost:11434"

_CONNECTION_ERROR_MESSAGE = (
    "Couldn't reach Ollama at {url}. Make sure Ollama is running "
    "(`ollama serve`) and you've pulled a model (`ollama pull llama3`)."
)


class OllamaProvider:
    def __init__(self, base_url: str = OLLAMA_BASE_URL) -> None:
        self.base_url = base_url

    async def complete(self, prompt: str, params: dict) -> str:
        model = params.get("model")
        if not model:
            raise ValueError("params must include 'model' for OllamaProvider.complete")

        async with httpx.AsyncClient(base_url=self.base_url, timeout=120) as client:
            try:
                response = await client.post(
                    "/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False, **params},
                )
            except httpx.ConnectError as exc:
                raise ConnectionError(
                    _CONNECTION_ERROR_MESSAGE.format(url=self.base_url)
                ) from exc

        response.raise_for_status()
        return response.json()["response"]

    async def list_models(self) -> list[str]:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=10) as client:
            try:
                response = await client.get("/api/tags")
            except httpx.ConnectError as exc:
                raise ConnectionError(
                    _CONNECTION_ERROR_MESSAGE.format(url=self.base_url)
                ) from exc

        response.raise_for_status()
        return [model["name"] for model in response.json()["models"]]
