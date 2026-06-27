import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.config import settings


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # concurrent reads during writes
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS prompts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS prompt_versions (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_id      INTEGER NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
                version_number INTEGER NOT NULL,
                template       TEXT NOT NULL,
                variables_json TEXT NOT NULL DEFAULT '[]',
                created_at     TEXT NOT NULL DEFAULT (datetime('now')),
                note           TEXT,
                UNIQUE(prompt_id, version_number)
            );

            CREATE TABLE IF NOT EXISTS datasets (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS test_cases (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id      INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
                input_vars_json TEXT NOT NULL DEFAULT '{}',
                expected_output TEXT,
                created_at      TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS runs (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_version_id INTEGER NOT NULL REFERENCES prompt_versions(id),
                dataset_id        INTEGER NOT NULL REFERENCES datasets(id),
                provider          TEXT NOT NULL,
                model             TEXT NOT NULL,
                params_json       TEXT NOT NULL DEFAULT '{}',
                status            TEXT NOT NULL DEFAULT 'pending',
                created_at        TEXT NOT NULL DEFAULT (datetime('now')),
                completed_at      TEXT,
                error             TEXT
            );

            CREATE TABLE IF NOT EXISTS results (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id       INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                test_case_id INTEGER NOT NULL REFERENCES test_cases(id),
                raw_output   TEXT,
                metrics_json TEXT NOT NULL DEFAULT '{}',
                latency_ms   INTEGER,
                cached       INTEGER NOT NULL DEFAULT 0,
                error        TEXT
            );

            CREATE TABLE IF NOT EXISTS cache (
                key        TEXT PRIMARY KEY,
                response   TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
        """)
