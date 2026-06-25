from typing import Protocol


class Provider(Protocol):
    async def complete(self, prompt: str, params: dict) -> str: ...

    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class RateLimitError(Exception):
    pass
