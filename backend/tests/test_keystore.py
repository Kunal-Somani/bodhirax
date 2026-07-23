import platform
import stat
from pathlib import Path

import pytest

from app import keystore


@pytest.fixture
def temp_keystore(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    config_dir = tmp_path / ".bodhirax"
    monkeypatch.setattr(keystore, "_CONFIG_DIR", config_dir)
    monkeypatch.setattr(keystore, "_CONFIG_FILE", config_dir / "config.json")
    return config_dir


def test_set_then_get_round_trip(temp_keystore: Path) -> None:
    keystore.set_key("openai", "sk-test-123")
    assert keystore.get_key("openai") == "sk-test-123"


def test_get_missing_provider_returns_none(temp_keystore: Path) -> None:
    assert keystore.get_key("openai") is None


def test_set_key_overwrites_existing(temp_keystore: Path) -> None:
    keystore.set_key("openai", "first-key")
    keystore.set_key("openai", "second-key")
    assert keystore.get_key("openai") == "second-key"


def test_delete_key_removes_provider(temp_keystore: Path) -> None:
    keystore.set_key("openai", "sk-test-123")
    keystore.delete_key("openai")
    assert keystore.get_key("openai") is None


def test_delete_missing_provider_is_a_no_op(temp_keystore: Path) -> None:
    keystore.delete_key("openai")
    assert keystore.get_key("openai") is None


def test_list_providers_returns_configured_names(temp_keystore: Path) -> None:
    keystore.set_key("openai", "sk-test-123")
    keystore.set_key("anthropic", "sk-ant-456")
    assert set(keystore.list_providers()) == {"openai", "anthropic"}


def test_list_providers_empty_when_nothing_configured(temp_keystore: Path) -> None:
    assert keystore.list_providers() == []


@pytest.mark.skipif(platform.system() == "Windows", reason="chmod is a no-op on Windows")
def test_config_dir_has_owner_only_permissions(temp_keystore: Path) -> None:
    keystore.set_key("openai", "sk-test-123")
    mode = stat.S_IMODE(temp_keystore.stat().st_mode)
    assert mode == 0o700


@pytest.mark.skipif(platform.system() == "Windows", reason="chmod is a no-op on Windows")
def test_config_file_has_owner_only_permissions(temp_keystore: Path) -> None:
    keystore.set_key("openai", "sk-test-123")
    config_file = temp_keystore / "config.json"
    mode = stat.S_IMODE(config_file.stat().st_mode)
    assert mode == 0o600


def test_read_recovers_from_corrupt_json(temp_keystore: Path) -> None:
    keystore._ensure_config()
    keystore._CONFIG_FILE.write_text("{not valid json")
    assert keystore.get_key("openai") is None
