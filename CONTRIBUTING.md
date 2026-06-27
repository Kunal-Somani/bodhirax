# Contributing

## Dev environment setup

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

`requirements-dev.txt` pulls in `requirements.txt` plus ruff, mypy, and pre-commit. If you only want to run the app, `pip install -r requirements.txt` is enough.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The API binds to `127.0.0.1:8000`, the frontend to `localhost:3000`. No paid API keys are required to run the app — Ollama and the local-only paths work out of the box.

Running tests:

```bash
cd backend
pytest
```

**Tests cover the core backend modules** (metrics, cache, keystore, providers, orchestrator, routes) but are not exhaustive — passing CI is a signal, not a guarantee. Verify behavior yourself for anything the tests don't touch.

### Linting and type checking

```bash
cd backend
ruff check .
ruff format .
mypy app/
```

`mypy` only checks `app/`, not `tests/` — test code is typed where it's easy but not held to the same bar.

### pre-commit

Install the git hook once per clone so lint/format/type issues are caught before you commit, not in CI:

```bash
pip install -r backend/requirements-dev.txt
pre-commit install
```

After that, `git commit` runs ruff, ruff-format, mypy, and basic whitespace/EOF fixes automatically. Run it manually against everything with `pre-commit run --all-files`.

## Code rules

- Minimal comments — only for non-obvious "why", never restating what the code does. No commented-out code, no `# TODO` left in.
- Type everything in Python: function signatures, return types, `list[str]` / `str | None` style.
- No AI-tell phrasing in code, comments, commit messages, or docs. Banned: "leverage", "utilize", "robust", "seamless", "cutting-edge", "delve", "it's worth noting".
- Don't swallow errors — handle them meaningfully or re-raise with context. No bare `except: pass`.
- No premature abstraction. Build the concrete case first.
- One responsibility per file.
- Match the patterns already in the codebase instead of inventing a new way to do something.

Full rules: [docs/architecture.md](docs/architecture.md).

## Adding a provider

A provider is one file in `backend/app/providers/`, registered in `backend/app/providers/factory.py`.

1. Copy `backend/app/providers/groq.py` as your starting point — it's the shortest example of the pattern (auth via `keystore`, an HTTP call, mapped error handling for missing/invalid keys and rate limits).
2. Implement `complete(self, prompt: str, params: dict) -> str`.
3. Add your provider class to `_KEYED_PROVIDERS` in `factory.py` (or to the unkeyed set if it needs no API key, like `ollama`).

## Adding a metric

A metric is one function, registered in `backend/app/metrics/registry.py`.

1. Look at `backend/app/metrics/exact.py` or `fuzzy.py` for the signature: `(raw_output, expected_output, ctx) -> float` (sync or async).
2. Add your function to the `METRICS` dict in `registry.py`.

## PR process

- Branch off `main`.
- One focused change per PR — if it touches two unrelated things, split it.
- CI must pass.
- We squash-merge. Don't worry about cleaning up your commit history before review; it gets collapsed into one commit on merge.

## Commit messages

Imperative mood, lowercase, concise:

```
add groq provider
fix cache key collision on params
handle ollama connection refused
```

One logical change per commit where practical. No AI-generated verbosity — not "This commit refactors and enhances...".
