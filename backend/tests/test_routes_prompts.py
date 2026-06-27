from fastapi.testclient import TestClient


def test_create_prompt_returns_201(client: TestClient) -> None:
    response = client.post("/api/prompts", json={"name": "greeting"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "greeting"
    assert "id" in body


def test_create_prompt_duplicate_name_returns_409(client: TestClient) -> None:
    client.post("/api/prompts", json={"name": "greeting"})
    response = client.post("/api/prompts", json={"name": "greeting"})
    assert response.status_code == 409


def test_list_prompts_returns_created_prompts(client: TestClient) -> None:
    client.post("/api/prompts", json={"name": "greeting"})
    client.post("/api/prompts", json={"name": "farewell"})

    response = client.get("/api/prompts")
    assert response.status_code == 200
    names = {p["name"] for p in response.json()}
    assert names == {"greeting", "farewell"}


def test_create_prompt_version_returns_201(client: TestClient) -> None:
    prompt = client.post("/api/prompts", json={"name": "greeting"}).json()

    response = client.post(
        f"/api/prompts/{prompt['id']}/versions",
        json={"template": "Hello {{name}}", "variables": ["name"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["version_number"] == 1
    assert body["template"] == "Hello {{name}}"


def test_create_prompt_version_increments_version_number(client: TestClient) -> None:
    prompt = client.post("/api/prompts", json={"name": "greeting"}).json()
    client.post(f"/api/prompts/{prompt['id']}/versions", json={"template": "v1"})

    response = client.post(f"/api/prompts/{prompt['id']}/versions", json={"template": "v2"})
    assert response.json()["version_number"] == 2


def test_create_prompt_version_unknown_prompt_returns_404(client: TestClient) -> None:
    response = client.post("/api/prompts/999/versions", json={"template": "Hello"})
    assert response.status_code == 404


def test_list_prompt_versions_returns_versions_newest_first(client: TestClient) -> None:
    prompt = client.post("/api/prompts", json={"name": "greeting"}).json()
    client.post(f"/api/prompts/{prompt['id']}/versions", json={"template": "v1"})
    client.post(f"/api/prompts/{prompt['id']}/versions", json={"template": "v2"})

    response = client.get(f"/api/prompts/{prompt['id']}/versions")
    versions = response.json()
    assert [v["version_number"] for v in versions] == [2, 1]


def test_list_prompt_versions_unknown_prompt_returns_404(client: TestClient) -> None:
    response = client.get("/api/prompts/999/versions")
    assert response.status_code == 404
