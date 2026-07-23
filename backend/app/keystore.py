# API keys live here — never in env vars, never in logs, never returned by endpoints.
# File is created with 0600 permissions (owner read/write only).

import json
import platform
import subprocess
from pathlib import Path

from app.logger import log

_CONFIG_DIR = Path.home() / ".bodhirax"
_CONFIG_FILE = _CONFIG_DIR / "config.json"


def _restrict_permissions(path: Path) -> None:
    if platform.system() == "Windows":
        result = subprocess.run(
            ["icacls", str(path), "/inheritance:r", "/grant:r", "%USERNAME%:F"],
            capture_output=True,
        )
        if result.returncode != 0:
            log.warning(
                "keystore file ACLs could not be restricted on Windows; "
                "file is protected only by your user profile"
            )
    else:
        path.chmod(0o600)


def _ensure_config() -> None:
    _CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not _CONFIG_FILE.exists():
        _CONFIG_FILE.write_text("{}")
        _restrict_permissions(_CONFIG_FILE)


def _read() -> dict:
    _ensure_config()
    try:
        return json.loads(_CONFIG_FILE.read_text())
    except json.JSONDecodeError:
        return {}


def _write(data: dict) -> None:
    _ensure_config()
    _CONFIG_FILE.write_text(json.dumps(data, indent=2))
    _restrict_permissions(_CONFIG_FILE)


def get_key(provider: str) -> str | None:
    return _read().get(provider)


def set_key(provider: str, key: str) -> None:
    data = _read()
    data[provider] = key
    _write(data)


def delete_key(provider: str) -> None:
    data = _read()
    data.pop(provider, None)
    _write(data)


def list_providers() -> list[str]:
    return list(_read().keys())
