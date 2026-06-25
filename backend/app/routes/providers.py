from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import keystore
from app.providers.factory import get_provider, list_provider_names, provider_needs_key

router = APIRouter(prefix="/api/providers", tags=["providers"])


class SetKeyRequest(BaseModel):
    key: str


@router.get("")
async def list_providers() -> list[dict]:
    configured = set(keystore.list_providers())
    return [
        {
            "name": name,
            "needs_key": provider_needs_key(name),
            "configured": not provider_needs_key(name) or name in configured,
        }
        for name in list_provider_names()
    ]


@router.post("/{name}/key")
async def set_provider_key(name: str, body: SetKeyRequest) -> dict:
    if name not in list_provider_names():
        raise HTTPException(status_code=404, detail=f"unknown provider: {name}")
    keystore.set_key(name, body.key)
    return {"name": name, "configured": True}


@router.get("/{name}/models")
async def list_provider_models(name: str) -> list[str]:
    if name not in list_provider_names():
        raise HTTPException(status_code=404, detail=f"unknown provider: {name}")

    provider = get_provider(name)
    if not hasattr(provider, "list_models"):
        raise HTTPException(
            status_code=501, detail=f"{name} does not support listing models"
        )

    try:
        return await provider.list_models()
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
