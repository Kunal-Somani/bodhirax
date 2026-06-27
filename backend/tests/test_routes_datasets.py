from fastapi.testclient import TestClient


def test_create_dataset_returns_201(client: TestClient) -> None:
    response = client.post("/api/datasets", json={"name": "qa-set"})
    assert response.status_code == 201
    assert response.json()["name"] == "qa-set"


def test_create_dataset_duplicate_name_returns_409(client: TestClient) -> None:
    client.post("/api/datasets", json={"name": "qa-set"})
    response = client.post("/api/datasets", json={"name": "qa-set"})
    assert response.status_code == 409


def test_list_datasets_returns_created_datasets(client: TestClient) -> None:
    client.post("/api/datasets", json={"name": "qa-set"})
    response = client.get("/api/datasets")
    assert response.status_code == 200
    assert response.json()[0]["name"] == "qa-set"


def test_create_test_case_returns_201(client: TestClient) -> None:
    dataset = client.post("/api/datasets", json={"name": "qa-set"}).json()

    response = client.post(
        f"/api/datasets/{dataset['id']}/cases",
        json={"input_vars": {"question": "2+2?"}, "expected_output": "4"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["input_vars"] == {"question": "2+2?"}
    assert body["expected_output"] == "4"


def test_create_test_case_unknown_dataset_returns_404(client: TestClient) -> None:
    response = client.post("/api/datasets/999/cases", json={"input_vars": {}})
    assert response.status_code == 404


def test_list_test_cases_returns_cases_for_dataset(client: TestClient) -> None:
    dataset = client.post("/api/datasets", json={"name": "qa-set"}).json()
    client.post(f"/api/datasets/{dataset['id']}/cases", json={"input_vars": {"x": "1"}})
    client.post(f"/api/datasets/{dataset['id']}/cases", json={"input_vars": {"x": "2"}})

    response = client.get(f"/api/datasets/{dataset['id']}/cases")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_test_cases_unknown_dataset_returns_404(client: TestClient) -> None:
    response = client.get("/api/datasets/999/cases")
    assert response.status_code == 404


def test_delete_test_case_returns_204(client: TestClient) -> None:
    dataset = client.post("/api/datasets", json={"name": "qa-set"}).json()
    case = client.post(f"/api/datasets/{dataset['id']}/cases", json={"input_vars": {"x": "1"}}).json()

    response = client.delete(f"/api/datasets/{dataset['id']}/cases/{case['id']}")
    assert response.status_code == 204

    remaining = client.get(f"/api/datasets/{dataset['id']}/cases").json()
    assert remaining == []


def test_delete_test_case_unknown_case_returns_404(client: TestClient) -> None:
    dataset = client.post("/api/datasets", json={"name": "qa-set"}).json()
    response = client.delete(f"/api/datasets/{dataset['id']}/cases/999")
    assert response.status_code == 404
