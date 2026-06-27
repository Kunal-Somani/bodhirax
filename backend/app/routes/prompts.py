import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import get_db

router = APIRouter(prefix="/api/prompts", tags=["prompts"])


class CreatePromptRequest(BaseModel):
    name: str


class CreatePromptVersionRequest(BaseModel):
    template: str
    variables: list[str] = []
    note: str | None = None


@router.post("", status_code=201)
async def create_prompt(body: CreatePromptRequest) -> dict:
    with get_db() as conn:
        try:
            cursor = conn.execute("INSERT INTO prompts (name) VALUES (?)", (body.name,))
        except Exception as exc:
            raise HTTPException(status_code=409, detail=f"prompt name already exists: {body.name}") from exc
        prompt_id = cursor.lastrowid
    return {"id": prompt_id, "name": body.name}


@router.get("")
async def list_prompts() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT id, name, created_at FROM prompts ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


@router.post("/{prompt_id}/versions", status_code=201)
async def create_prompt_version(prompt_id: int, body: CreatePromptVersionRequest) -> dict:
    with get_db() as conn:
        prompt = conn.execute("SELECT id FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
        if prompt is None:
            raise HTTPException(status_code=404, detail=f"prompt not found: {prompt_id}")

        last_version = conn.execute(
            "SELECT MAX(version_number) AS max_version FROM prompt_versions WHERE prompt_id = ?",
            (prompt_id,),
        ).fetchone()
        version_number = (last_version["max_version"] or 0) + 1

        cursor = conn.execute(
            "INSERT INTO prompt_versions (prompt_id, version_number, template, variables_json, note) "
            "VALUES (?, ?, ?, ?, ?)",
            (prompt_id, version_number, body.template, json.dumps(body.variables), body.note),
        )
        version_id = cursor.lastrowid

    return {
        "id": version_id,
        "prompt_id": prompt_id,
        "version_number": version_number,
        "template": body.template,
        "variables": body.variables,
        "note": body.note,
    }


@router.get("/{prompt_id}/versions")
async def list_prompt_versions(prompt_id: int) -> list[dict]:
    with get_db() as conn:
        prompt = conn.execute("SELECT id FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
        if prompt is None:
            raise HTTPException(status_code=404, detail=f"prompt not found: {prompt_id}")

        rows = conn.execute(
            "SELECT id, prompt_id, version_number, template, variables_json, created_at, note "
            "FROM prompt_versions WHERE prompt_id = ? ORDER BY version_number DESC",
            (prompt_id,),
        ).fetchall()

    versions = []
    for row in rows:
        version = dict(row)
        version["variables"] = json.loads(version.pop("variables_json"))
        versions.append(version)
    return versions
