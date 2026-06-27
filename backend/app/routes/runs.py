import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app import progress
from app.db import get_db
from app.models.run import PromptVersion, TestCase
from app.orchestrator import enqueue_run

router = APIRouter(prefix="/api/runs", tags=["runs"])

_EPSILON = {
    "exact": 0.01,
    "fuzzy": 0.01,
    "embedding": 0.02,
    "llm_judge": 0.5,
}
_DEFAULT_EPSILON = 0.01


class CreateRunRequest(BaseModel):
    prompt_version_id: int
    dataset_id: int
    provider: str
    model: str
    params: dict = {}
    metrics: list[str]


@router.post("", status_code=202)
async def create_run(body: CreateRunRequest) -> dict:
    with get_db() as conn:
        version_row = conn.execute(
            "SELECT id, template FROM prompt_versions WHERE id = ?", (body.prompt_version_id,)
        ).fetchone()
        if version_row is None:
            raise HTTPException(status_code=404, detail=f"prompt version not found: {body.prompt_version_id}")

        case_rows = conn.execute(
            "SELECT id, input_vars_json, expected_output FROM test_cases WHERE dataset_id = ?",
            (body.dataset_id,),
        ).fetchall()
        if not case_rows:
            raise HTTPException(status_code=404, detail=f"dataset has no test cases: {body.dataset_id}")

    prompt_version = PromptVersion(id=version_row["id"], template=version_row["template"])
    test_cases = [
        TestCase(
            id=row["id"],
            input_vars=json.loads(row["input_vars_json"]),
            expected_output=row["expected_output"],
        )
        for row in case_rows
    ]

    run_id = enqueue_run(
        body.prompt_version_id,
        body.dataset_id,
        prompt_version,
        test_cases,
        body.provider,
        body.model,
        body.params,
        body.metrics,
    )
    return {"run_id": run_id}


@router.get("")
async def list_runs() -> list[dict]:
    with get_db() as conn:
        runs = conn.execute(
            "SELECT id, prompt_version_id, dataset_id, provider, model, status, "
            "created_at, completed_at, error FROM runs ORDER BY created_at DESC"
        ).fetchall()

        summaries = []
        for run in runs:
            results = conn.execute(
                "SELECT metrics_json, latency_ms, error FROM results WHERE run_id = ?", (run["id"],)
            ).fetchall()

            metric_totals: dict[str, list[float]] = {}
            error_count = 0
            total_latency_ms = 0
            for result in results:
                if result["error"] is not None:
                    error_count += 1
                    continue
                total_latency_ms += result["latency_ms"] or 0
                for name, score in json.loads(result["metrics_json"]).items():
                    metric_totals.setdefault(name, []).append(score)

            avg_metrics = {name: sum(scores) / len(scores) for name, scores in metric_totals.items()}

            summary = dict(run)
            summary["avg_metrics"] = avg_metrics
            summary["error_count"] = error_count
            summary["total_latency_ms"] = total_latency_ms
            summaries.append(summary)

    return summaries


@router.get("/compare")
async def compare_runs(a: int, b: int) -> dict:
    with get_db() as conn:
        run_a = conn.execute("SELECT id FROM runs WHERE id = ?", (a,)).fetchone()
        run_b = conn.execute("SELECT id FROM runs WHERE id = ?", (b,)).fetchone()
        if run_a is None:
            raise HTTPException(status_code=404, detail=f"run not found: {a}")
        if run_b is None:
            raise HTTPException(status_code=404, detail=f"run not found: {b}")

        results_a = conn.execute(
            "SELECT test_case_id, raw_output, metrics_json, error FROM results WHERE run_id = ?", (a,)
        ).fetchall()
        results_b = conn.execute(
            "SELECT test_case_id, raw_output, metrics_json, error FROM results WHERE run_id = ?", (b,)
        ).fetchall()

    by_case_a = {row["test_case_id"]: row for row in results_a}
    by_case_b = {row["test_case_id"]: row for row in results_b}
    shared_case_ids = sorted(set(by_case_a) & set(by_case_b))

    cases = []
    for test_case_id in shared_case_ids:
        row_a = by_case_a[test_case_id]
        row_b = by_case_b[test_case_id]

        metrics_a = json.loads(row_a["metrics_json"]) if row_a["error"] is None else {}
        metrics_b = json.loads(row_b["metrics_json"]) if row_b["error"] is None else {}

        deltas = {}
        for metric_name in set(metrics_a) | set(metrics_b):
            score_a = metrics_a.get(metric_name)
            score_b = metrics_b.get(metric_name)
            if score_a is None or score_b is None:
                deltas[metric_name] = {"delta": None, "classification": "unknown"}
                continue

            delta = score_b - score_a
            epsilon = _EPSILON.get(metric_name, _DEFAULT_EPSILON)
            if abs(delta) <= epsilon:
                classification = "same"
            elif delta > 0:
                classification = "improved"
            else:
                classification = "regressed"

            deltas[metric_name] = {"delta": delta, "classification": classification}

        cases.append(
            {
                "test_case_id": test_case_id,
                "raw_output_a": row_a["raw_output"],
                "raw_output_b": row_b["raw_output"],
                "metrics": deltas,
            }
        )

    return {"run_a": a, "run_b": b, "cases": cases}


@router.get("/{run_id}")
async def get_run(run_id: int) -> dict:
    with get_db() as conn:
        run = conn.execute(
            "SELECT id, prompt_version_id, dataset_id, provider, model, params_json, "
            "status, created_at, completed_at, error FROM runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        if run is None:
            raise HTTPException(status_code=404, detail=f"run not found: {run_id}")

        results = conn.execute(
            "SELECT id, run_id, test_case_id, raw_output, metrics_json, latency_ms, cached, error "
            "FROM results WHERE run_id = ? ORDER BY id",
            (run_id,),
        ).fetchall()

    run_dict = dict(run)
    run_dict["params"] = json.loads(run_dict.pop("params_json"))

    results_list = []
    for result in results:
        result_dict = dict(result)
        result_dict["metrics"] = json.loads(result_dict.pop("metrics_json"))
        results_list.append(result_dict)

    run_dict["results"] = results_list
    return run_dict


@router.get("/{run_id}/stream")
async def stream_run(run_id: int) -> StreamingResponse:
    with get_db() as conn:
        run = conn.execute("SELECT id FROM runs WHERE id = ?", (run_id,)).fetchone()
    if run is None:
        raise HTTPException(status_code=404, detail=f"run not found: {run_id}")

    async def event_generator() -> AsyncIterator[str]:
        sent = 0
        while True:
            events = progress.get_events(run_id)
            for event in events[sent:]:
                yield f"data: {json.dumps(event)}\n\n"
                if event["type"] == "run_completed":
                    return
            sent = len(events)
            await asyncio.sleep(0.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
