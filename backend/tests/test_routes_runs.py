import json

import pytest
from fastapi.testclient import TestClient

from app.db import get_db


def _make_prompt_version(client: TestClient) -> int:
    prompt = client.post("/api/prompts", json={"name": "greeting"}).json()
    version = client.post(f"/api/prompts/{prompt['id']}/versions", json={"template": "Hi {{name}}"}).json()
    return version["id"]


def _make_dataset_with_case(client: TestClient) -> int:
    dataset = client.post("/api/datasets", json={"name": "qa-set"}).json()
    client.post(f"/api/datasets/{dataset['id']}/cases", json={"input_vars": {"name": "Ada"}})
    return dataset["id"]


def test_create_run_returns_202_and_run_id(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.routes.runs.enqueue_run", lambda *a, **k: 1)

    prompt_version_id = _make_prompt_version(client)
    dataset_id = _make_dataset_with_case(client)

    response = client.post(
        "/api/runs",
        json={
            "prompt_version_id": prompt_version_id,
            "dataset_id": dataset_id,
            "provider": "ollama",
            "model": "llama3",
            "metrics": ["exact"],
        },
    )
    assert response.status_code == 202
    assert response.json() == {"run_id": 1}


def test_create_run_unknown_prompt_version_returns_404(client: TestClient) -> None:
    dataset_id = _make_dataset_with_case(client)
    response = client.post(
        "/api/runs",
        json={
            "prompt_version_id": 999,
            "dataset_id": dataset_id,
            "provider": "ollama",
            "model": "llama3",
            "metrics": [],
        },
    )
    assert response.status_code == 404


def test_create_run_dataset_with_no_cases_returns_404(client: TestClient) -> None:
    prompt_version_id = _make_prompt_version(client)
    dataset = client.post("/api/datasets", json={"name": "empty-set"}).json()

    response = client.post(
        "/api/runs",
        json={
            "prompt_version_id": prompt_version_id,
            "dataset_id": dataset["id"],
            "provider": "ollama",
            "model": "llama3",
            "metrics": [],
        },
    )
    assert response.status_code == 404


def _insert_run_with_results(prompt_version_id: int, dataset_id: int) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO runs (prompt_version_id, dataset_id, provider, model, status) "
            "VALUES (?, ?, 'ollama', 'llama3', 'completed')",
            (prompt_version_id, dataset_id),
        )
        run_id = cursor.lastrowid

        case = conn.execute(
            "INSERT INTO test_cases (dataset_id, input_vars_json, expected_output) "
            "VALUES (?, '{}', 'hi Ada')",
            (dataset_id,),
        )
        test_case_id = case.lastrowid

        conn.execute(
            "INSERT INTO results (run_id, test_case_id, raw_output, metrics_json, latency_ms, cached) "
            "VALUES (?, ?, 'hi Ada', ?, 120, 0)",
            (run_id, test_case_id, json.dumps({"exact": 1.0})),
        )
    return run_id


def test_list_runs_includes_avg_metrics(client: TestClient) -> None:
    prompt_version_id = _make_prompt_version(client)
    dataset_id = _make_dataset_with_case(client)
    _insert_run_with_results(prompt_version_id, dataset_id)

    response = client.get("/api/runs")
    assert response.status_code == 200
    run = response.json()[0]
    assert run["avg_metrics"] == {"exact": 1.0}
    assert run["error_count"] == 0


def test_get_run_returns_results(client: TestClient) -> None:
    prompt_version_id = _make_prompt_version(client)
    dataset_id = _make_dataset_with_case(client)
    run_id = _insert_run_with_results(prompt_version_id, dataset_id)

    response = client.get(f"/api/runs/{run_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert len(body["results"]) == 1


def test_get_run_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get("/api/runs/999")
    assert response.status_code == 404


def test_compare_runs_classifies_improved_and_regressed(client: TestClient) -> None:
    prompt_version_id = _make_prompt_version(client)
    dataset_id = _make_dataset_with_case(client)

    with get_db() as conn:
        run_a = conn.execute(
            "INSERT INTO runs (prompt_version_id, dataset_id, provider, model, status) "
            "VALUES (?, ?, 'ollama', 'llama3', 'completed')",
            (prompt_version_id, dataset_id),
        ).lastrowid
        run_b = conn.execute(
            "INSERT INTO runs (prompt_version_id, dataset_id, provider, model, status) "
            "VALUES (?, ?, 'ollama', 'llama3', 'completed')",
            (prompt_version_id, dataset_id),
        ).lastrowid
        case_id = conn.execute(
            "INSERT INTO test_cases (dataset_id, input_vars_json) VALUES (?, '{}')", (dataset_id,)
        ).lastrowid

        conn.execute(
            "INSERT INTO results (run_id, test_case_id, raw_output, metrics_json, cached) "
            "VALUES (?, ?, 'a', ?, 0)",
            (run_a, case_id, json.dumps({"exact": 0.0})),
        )
        conn.execute(
            "INSERT INTO results (run_id, test_case_id, raw_output, metrics_json, cached) "
            "VALUES (?, ?, 'b', ?, 0)",
            (run_b, case_id, json.dumps({"exact": 1.0})),
        )

    response = client.get(f"/api/runs/compare?a={run_a}&b={run_b}")
    assert response.status_code == 200
    case = response.json()["cases"][0]
    assert case["metrics"]["exact"]["classification"] == "improved"


def test_compare_runs_unknown_run_returns_404(client: TestClient) -> None:
    response = client.get("/api/runs/compare?a=999&b=998")
    assert response.status_code == 404
