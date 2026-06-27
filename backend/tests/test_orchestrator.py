import json

import pytest

from app import cache
from app.db import get_db
from app.models.run import PromptVersion, TestCase
from app.orchestrator import run_evaluation


class _StubProvider:
    def __init__(self, response: str | Exception = "stub response") -> None:
        self.response = response
        self.calls: list[tuple[str, dict]] = []

    async def complete(self, prompt: str, params: dict) -> str:
        self.calls.append((prompt, params))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def _insert_run_and_dataset() -> tuple[int, int]:
    with get_db() as conn:
        prompt_id = conn.execute("INSERT INTO prompts (name) VALUES ('stub-prompt')").lastrowid
        prompt_version_id = conn.execute(
            "INSERT INTO prompt_versions (prompt_id, version_number, template) VALUES (?, 1, 'stub')",
            (prompt_id,),
        ).lastrowid
        dataset_id = conn.execute("INSERT INTO datasets (name) VALUES ('stub-dataset')").lastrowid

        run_id = conn.execute(
            "INSERT INTO runs (prompt_version_id, dataset_id, provider, model, status) "
            "VALUES (?, ?, 'stub', 'stub-model', 'pending')",
            (prompt_version_id, dataset_id),
        ).lastrowid
        return run_id, dataset_id


def _insert_test_case(dataset_id: int, input_vars: dict, expected_output: str | None) -> TestCase:
    with get_db() as conn:
        test_case_id = conn.execute(
            "INSERT INTO test_cases (dataset_id, input_vars_json, expected_output) VALUES (?, ?, ?)",
            (dataset_id, json.dumps(input_vars), expected_output),
        ).lastrowid
    return TestCase(id=test_case_id, input_vars=input_vars, expected_output=expected_output)


def _get_run_status(run_id: int) -> str:
    with get_db() as conn:
        row = conn.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()
    return row["status"]


def _get_results(run_id: int) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM results WHERE run_id = ?", (run_id,)).fetchall()
    return [dict(row) for row in rows]


@pytest.fixture(autouse=True)
def _patch_provider(monkeypatch: pytest.MonkeyPatch):
    stub = _StubProvider()

    def fake_get_provider(name: str):
        return stub

    monkeypatch.setattr("app.orchestrator.get_provider", fake_get_provider)
    return stub


@pytest.mark.asyncio
async def test_run_evaluation_completes_and_records_results(temp_db: None, _patch_provider) -> None:
    run_id, dataset_id = _insert_run_and_dataset()
    prompt_version = PromptVersion(id=1, template="Say hi to {{name}}")
    test_cases = [_insert_test_case(dataset_id, {"name": "Ada"}, "hi Ada")]

    await run_evaluation(run_id, prompt_version, test_cases, "stub", "stub-model", {}, ["exact"])

    assert _get_run_status(run_id) == "completed"
    results = _get_results(run_id)
    assert len(results) == 1
    assert results[0]["error"] is None


@pytest.mark.asyncio
async def test_run_evaluation_one_failing_case_does_not_abort_run(
    temp_db: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = {"n": 0}

    class FlakyProvider:
        async def complete(self, prompt: str, params: dict) -> str:
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("simulated provider failure")
            return "ok response"

    monkeypatch.setattr("app.orchestrator.get_provider", lambda name: FlakyProvider())

    run_id, dataset_id = _insert_run_and_dataset()
    prompt_version = PromptVersion(id=1, template="Echo {{x}}")
    test_cases = [
        _insert_test_case(dataset_id, {"x": "one"}, "one"),
        _insert_test_case(dataset_id, {"x": "two"}, "two"),
    ]

    await run_evaluation(run_id, prompt_version, test_cases, "stub", "stub-model", {}, ["exact"])

    assert _get_run_status(run_id) == "completed"
    results = sorted(_get_results(run_id), key=lambda r: r["test_case_id"])
    assert results[0]["error"] is not None
    assert results[1]["error"] is None


@pytest.mark.asyncio
async def test_run_evaluation_template_error_records_case_error_without_calling_provider(
    temp_db: None, _patch_provider
) -> None:
    run_id, dataset_id = _insert_run_and_dataset()
    prompt_version = PromptVersion(id=1, template="Hello {{missing_var}}")
    test_cases = [_insert_test_case(dataset_id, {}, None)]

    await run_evaluation(run_id, prompt_version, test_cases, "stub", "stub-model", {}, [])

    assert _patch_provider.calls == []
    results = _get_results(run_id)
    assert "missing_var" in results[0]["error"]


@pytest.mark.asyncio
async def test_run_evaluation_cache_hit_skips_provider_call(temp_db: None, _patch_provider) -> None:
    run_id, dataset_id = _insert_run_and_dataset()
    prompt_version = PromptVersion(id=1, template="Echo {{x}}")
    test_case = _insert_test_case(dataset_id, {"x": "one"}, "cached value")

    key = cache.make_key(
        "Echo {{x}}", json.dumps({"x": "one"}, sort_keys=True), "stub-model", json.dumps({}, sort_keys=True)
    )
    cache.set(key, "cached value")

    await run_evaluation(run_id, prompt_version, [test_case], "stub", "stub-model", {}, ["exact"])

    assert _patch_provider.calls == []
    results = _get_results(run_id)
    assert results[0]["raw_output"] == "cached value"
    assert results[0]["cached"] == 1


@pytest.mark.asyncio
async def test_run_evaluation_sets_status_to_running_then_completed(temp_db: None, _patch_provider) -> None:
    run_id, dataset_id = _insert_run_and_dataset()
    prompt_version = PromptVersion(id=1, template="hi")
    test_cases = [_insert_test_case(dataset_id, {}, None)]

    assert _get_run_status(run_id) == "pending"
    await run_evaluation(run_id, prompt_version, test_cases, "stub", "stub-model", {}, [])
    assert _get_run_status(run_id) == "completed"
