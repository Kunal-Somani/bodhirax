from typing import Protocol


class Provider(Protocol):
    async def complete(self, prompt: str, params: dict) -> str: ...


class RateLimitError(Exception):
    pass
