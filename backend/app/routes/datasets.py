import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import get_db

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


class CreateDatasetRequest(BaseModel):
    name: str


class CreateTestCaseRequest(BaseModel):
    input_vars: dict
    expected_output: str | None = None


@router.post("", status_code=201)
async def create_dataset(body: CreateDatasetRequest) -> dict:
    with get_db() as conn:
        try:
            cursor = conn.execute("INSERT INTO datasets (name) VALUES (?)", (body.name,))
        except Exception as exc:
            raise HTTPException(status_code=409, detail=f"dataset name already exists: {body.name}") from exc
        dataset_id = cursor.lastrowid
    return {"id": dataset_id, "name": body.name}


@router.get("")
async def list_datasets() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT id, name, created_at FROM datasets ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


@router.post("/{dataset_id}/cases", status_code=201)
async def create_test_case(dataset_id: int, body: CreateTestCaseRequest) -> dict:
    with get_db() as conn:
        dataset = conn.execute("SELECT id FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if dataset is None:
            raise HTTPException(status_code=404, detail=f"dataset not found: {dataset_id}")

        cursor = conn.execute(
            "INSERT INTO test_cases (dataset_id, input_vars_json, expected_output) VALUES (?, ?, ?)",
            (dataset_id, json.dumps(body.input_vars), body.expected_output),
        )
        test_case_id = cursor.lastrowid

    return {
        "id": test_case_id,
        "dataset_id": dataset_id,
        "input_vars": body.input_vars,
        "expected_output": body.expected_output,
    }


@router.get("/{dataset_id}/cases")
async def list_test_cases(dataset_id: int) -> list[dict]:
    with get_db() as conn:
        dataset = conn.execute("SELECT id FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if dataset is None:
            raise HTTPException(status_code=404, detail=f"dataset not found: {dataset_id}")

        rows = conn.execute(
            "SELECT id, dataset_id, input_vars_json, expected_output, created_at "
            "FROM test_cases WHERE dataset_id = ? ORDER BY id",
            (dataset_id,),
        ).fetchall()

    cases = []
    for row in rows:
        case = dict(row)
        case["input_vars"] = json.loads(case.pop("input_vars_json"))
        cases.append(case)
    return cases


@router.delete("/{dataset_id}/cases/{case_id}", status_code=204)
async def delete_test_case(dataset_id: int, case_id: int) -> None:
    with get_db() as conn:
        case = conn.execute(
            "SELECT id FROM test_cases WHERE id = ? AND dataset_id = ?", (case_id, dataset_id)
        ).fetchone()
        if case is None:
            raise HTTPException(status_code=404, detail=f"test case not found: {case_id}")

        conn.execute("DELETE FROM test_cases WHERE id = ?", (case_id,))
