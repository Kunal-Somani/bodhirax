import pytest
from fastapi.testclient import TestClient

from app import keystore


@pytest.fixture(autouse=True)
def temp_keystore(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_dir = tmp_path / ".bodhirax"
    monkeypatch.setattr(keystore, "_CONFIG_DIR", config_dir)
    monkeypatch.setattr(keystore, "_CONFIG_FILE", config_dir / "config.json")


def test_list_providers_includes_ollama_as_always_configured(client: TestClient) -> None:
    response = client.get("/api/providers")
    assert response.status_code == 200
    ollama = next(p for p in response.json() if p["name"] == "ollama")
    assert ollama["needs_key"] is False
    assert ollama["configured"] is True


def test_list_providers_keyed_provider_unconfigured_by_default(client: TestClient) -> None:
    response = client.get("/api/providers")
    openai = next(p for p in response.json() if p["name"] == "openai")
    assert openai["needs_key"] is True
    assert openai["configured"] is False


def test_set_provider_key_marks_provider_configured(client: TestClient) -> None:
    set_response = client.post("/api/providers/openai/key", json={"key": "sk-test"})
    assert set_response.status_code == 200
    assert set_response.json()["configured"] is True

    list_response = client.get("/api/providers")
    openai = next(p for p in list_response.json() if p["name"] == "openai")
    assert openai["configured"] is True


def test_set_provider_key_unknown_provider_returns_404(client: TestClient) -> None:
    response = client.post("/api/providers/not-a-provider/key", json={"key": "x"})
    assert response.status_code == 404


def test_list_provider_models_unknown_provider_returns_404(client: TestClient) -> None:
    response = client.get("/api/providers/not-a-provider/models")
    assert response.status_code == 404


def test_list_provider_models_unsupported_provider_returns_501(client: TestClient) -> None:
    client.post("/api/providers/openai/key", json={"key": "sk-test"})
    response = client.get("/api/providers/openai/models")
    assert response.status_code == 501
