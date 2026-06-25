import hashlib

from app.db import get_db


def make_key(template: str, input_vars_json: str, model: str, params_json: str) -> str:
    raw = template + input_vars_json + model + params_json
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get(key: str) -> str | None:
    with get_db() as conn:
        row = conn.execute("SELECT response FROM cache WHERE key = ?", (key,)).fetchone()
    return row["response"] if row else None


def set(key: str, response: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO cache (key, response) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET response = excluded.response",
            (key, response),
        )
