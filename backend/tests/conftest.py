from collections.abc import Callable, Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_db


@pytest.fixture
def temp_db(tmp_path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(settings, "DATABASE_PATH", str(db_path))
    init_db()
    yield


@pytest.fixture
def client(temp_db: None) -> TestClient:
    from app.main import app

    return TestClient(app)


@pytest.fixture
def mock_transport() -> Callable[[int, dict | list], httpx.MockTransport]:
    def _make(status_code: int, json_body: dict | list) -> httpx.MockTransport:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code, json=json_body)

        return httpx.MockTransport(handler)

    return _make


@pytest.fixture
def patch_async_client(monkeypatch: pytest.MonkeyPatch) -> Callable[[httpx.MockTransport], None]:
    def _patch(transport: httpx.MockTransport) -> None:
        original_init = httpx.AsyncClient.__init__

        def patched_init(self, *args, **kwargs):
            kwargs["transport"] = transport
            original_init(self, *args, **kwargs)

        monkeypatch.setattr(httpx.AsyncClient, "__init__", patched_init)

    return _patch
