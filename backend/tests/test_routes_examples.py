from fastapi.testclient import TestClient


def test_list_examples_returns_known_sets(client: TestClient) -> None:
    response = client.get("/api/examples")
    assert response.status_code == 200
    assert set(response.json()) == {"sentiment", "extraction", "summarization"}


def test_load_example_returns_201_with_ids(client: TestClient) -> None:
    response = client.post("/api/examples/sentiment/load")
    assert response.status_code == 201
    body = response.json()
    assert "prompt_id" in body
    assert "prompt_version_id" in body
    assert "dataset_id" in body


def test_load_example_creates_queryable_prompt_and_dataset(client: TestClient) -> None:
    load_response = client.post("/api/examples/sentiment/load")
    body = load_response.json()

    prompts = client.get("/api/prompts").json()
    assert any(p["id"] == body["prompt_id"] for p in prompts)

    versions = client.get(f"/api/prompts/{body['prompt_id']}/versions").json()
    assert len(versions) == 1
    assert "{{text}}" in versions[0]["template"]

    datasets = client.get("/api/datasets").json()
    assert any(d["id"] == body["dataset_id"] for d in datasets)

    cases = client.get(f"/api/datasets/{body['dataset_id']}/cases").json()
    assert len(cases) >= 15
    assert all(c["expected_output"] in {"positive", "negative", "neutral"} for c in cases)


def test_load_unknown_example_returns_404(client: TestClient) -> None:
    response = client.post("/api/examples/does-not-exist/load")
    assert response.status_code == 404


def test_load_example_twice_returns_409_on_duplicate_name(client: TestClient) -> None:
    client.post("/api/examples/extraction/load")
    response = client.post("/api/examples/extraction/load")
    assert response.status_code == 409
