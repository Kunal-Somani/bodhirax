# Architecture

Internal reference for contributors. For the product pitch, see the root [README](../README.md).

## Topology

```mermaid
graph TD
    subgraph Client [Next.js · localhost:3000]
        PE[Prompt editor + versions]
        DS[Dataset table]
        RUN[Run launcher + live log]
        CMP[Run comparison]
        DASH[Regression dashboard]
    end

    subgraph Server [FastAPI · localhost:8000]
        API[REST + SSE routes]
        ORCH[Orchestrator]
        PROV[Provider factory]
        METRIC[Metric registry]
        CACHE[Response cache]
        DB[(SQLite)]
    end

    subgraph External [Outside the process]
        OLLAMA[Ollama · local daemon]
        APIS[OpenAI / Anthropic / Groq / HF]
    end

    PE --> API
    DS --> API
    RUN --> API
    CMP --> API
    DASH --> API
    API --> ORCH
    ORCH --> PROV
    ORCH --> METRIC
    ORCH --> CACHE
    ORCH --> DB
    PROV --> OLLAMA
    PROV --> APIS
    API --> DB
    ORCH -->|SSE| RUN
```

## Data model

Eight tables in one SQLite file (`bodhirax.db`, WAL mode, foreign keys on).

```
prompts(id, name, created_at)
prompt_versions(id, prompt_id, version_number, template, variables_json, created_at, note)

datasets(id, name, created_at)
test_cases(id, dataset_id, input_vars_json, expected_output, created_at)

runs(id, prompt_version_id, dataset_id, provider, model, params_json,
     status, created_at, completed_at, error)
results(id, run_id, test_case_id, raw_output, metrics_json,
        latency_ms, cached, error)

cache(key, response, created_at)
```

`prompt_versions`, `test_cases`, `runs`, and `results` cascade-delete from their parent. `metrics_json` on a result holds one score per enabled metric, e.g. `{"exact": 0.0, "embedding": 0.87}`.

The original architecture plan (Doc 2) listed four tables and didn't call out `cache` as a fifth — it exists because the content-addressable cache (below) needs somewhere to live, and SQLite was the obvious place since there's already a connection open.

## Routes

All routes live in `backend/app/routes/`, one file per resource, registered in `main.py`.

| File | Routes |
|---|---|
| `prompts.py` | `POST /api/prompts`, `GET /api/prompts`, `POST /api/prompts/{id}/versions`, `GET /api/prompts/{id}/versions` |
| `datasets.py` | `POST /api/datasets`, `GET /api/datasets`, `POST /api/datasets/{id}/cases`, `GET /api/datasets/{id}/cases`, `DELETE /api/datasets/{id}/cases/{case_id}` |
| `providers.py` | `GET /api/providers`, `POST /api/providers/{name}/key`, `GET /api/providers/{name}/models` |
| `runs.py` | `POST /api/runs`, `GET /api/runs`, `GET /api/runs/compare?a=&b=`, `GET /api/runs/{id}`, `GET /api/runs/{id}/stream` |
| `examples.py` | `GET /api/examples`, `POST /api/examples/{name}/load` |

Plus `GET /health` defined directly in `main.py`.

Routes hit `app/db.py`'s `get_db()` context manager directly with parameterized SQL — there's no ORM. Every request body is a Pydantic model; nothing parses raw dicts.

## The orchestrator

`backend/app/orchestrator.py` is what runs when you `POST /api/runs`. `create_run` validates the prompt version and dataset exist, then calls `enqueue_run`, which kicks off the actual work as a background asyncio task and returns immediately — the route responds `202` before any model call happens.

For each test case, the orchestrator:

1. Renders the prompt template by substituting `{{variable}}` with the case's input vars.
2. Computes a cache key: `sha256(template + input_vars_json + model + params_json)`.
3. Checks `cache` for that key. On a hit, reuses the stored response and skips the provider call entirely.
4. On a miss, calls the provider through a per-provider `asyncio.Semaphore` (concurrency limits are in `config.py` — 8 for Ollama, 3 for OpenAI/Anthropic, 5 for Groq, 2 for Hugging Face), retried up to 3 times with exponential backoff via `tenacity` on rate-limit and timeout errors.
5. Writes the response to the cache.
6. Scores the output against every metric enabled for the run, writes a `results` row, and pushes a progress event.

If a single case fails — template error, provider error, anything — the error is recorded on that case's `results` row and the run continues. One bad case doesn't take down the run. This matches Doc 2's "graceful partial failure" design as planned.

Progress events (`run_started`, `case_complete`, `case_error`, `run_completed`) go through `app/progress.py`, an in-memory per-run event log. `GET /api/runs/{id}/stream` polls it every 500ms and streams events as SSE until `run_completed`, then closes.

**Where this diverges from Doc 2:** the original plan described bootstrap confidence intervals on aggregate metrics, to flag when a score difference between two runs is statistically noise rather than a real change. That's not built. `GET /api/runs/compare` currently does a simpler per-case delta with a fixed epsilon per metric (`exact`/`fuzzy`: 0.01, `embedding`: 0.02, `llm_judge`: 0.5) and classifies each case as improved/regressed/same — useful, but it's case-by-case, not a confidence interval on the aggregate. If you want to pick up a meaningful contribution, this is it.

## Providers

One async class per provider in `backend/app/providers/`, all conforming informally to a `complete(prompt, params) -> str` interface. `OllamaProvider` and a couple of others also implement `list_models()`. The factory (`providers/factory.py`) maps a provider name string to a class:

```python
_KEYED_PROVIDERS = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "groq": GroqProvider,
    "huggingface": HuggingFaceProvider,
}
_PROVIDERS = {"ollama", *_KEYED_PROVIDERS}
```

`provider_needs_key(name)` is just `name != "ollama"`. Keys are read from `app/keystore.py` (`~/.bodhirax/config.json`, `0600`/`0700` perms) by name — a provider can only ever read its own key, there's no shared key bag passed around.

Doc 2 also specced an optional `embed()` method on the provider interface for provider-side embeddings. Not built — `embedding` metric scoring uses a local `sentence-transformers` model directly, not a provider call, so no provider needed an `embed()` method.

## Metrics

One function per metric, registered by name in `backend/app/metrics/registry.py`:

```python
METRICS = {
    "exact": exact,
    "fuzzy": fuzzy,
    "embedding": embedding,
    "llm_judge": llm_judge,
}
```

`exact` and `fuzzy` are sync; `embedding` loads `all-MiniLM-L6-v2` via `sentence-transformers` and computes cosine similarity; `llm_judge` is async and calls back into the provider factory using `judge_provider`/`judge_model` from the run's metric context.

User-facing methodology (when to use which, the LLM-judge bias notes) is in [docs/metrics.md](metrics.md), written for users rather than contributors. One divergence worth flagging here for contributors specifically: Doc 5 describes position-swapping as a mitigation for pairwise judge comparisons. bodhirax's `llm_judge` doesn't do pairwise comparison at all — it scores one output against a rubric, not two outputs against each other — so position bias as Doc 5 describes it doesn't apply to the current implementation. If pairwise judging gets added later, that mitigation would need to be built then, not assumed to already exist.

## Frontend

Next.js App Router, no server components doing data fetching — pages are client components (`"use client"`) that call the backend through `frontend/lib/api.ts`.

| Route | Page |
|---|---|
| `/` | Regression dashboard — recent runs, metric trend |
| `/prompts` | Prompt list, editor, version history |
| `/datasets` | Dataset list, test case table |
| `/runs/new` | Run launcher |
| `/runs/[id]` | Run detail, live SSE log while running |
| `/runs/compare?a=&b=` | Side-by-side run comparison |

## Security posture as actually built

- Backend binds to `127.0.0.1` by default (`config.py`), not `0.0.0.0`.
- CORS restricted to `http://localhost:3000`.
- Keys: `0600` file, never returned by any endpoint, never logged (the logger redacts `sk-`, `hf_`, `gsk_`, and similar key prefixes before writing).
- Every route takes a Pydantic model, not a raw dict. Every query is parameterized.

Doc 6 also specced response security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`) and `pip-audit`/`npm audit` in CI. Neither is implemented yet — CI currently runs ruff, mypy, and pytest on the backend and eslint plus a production build on the frontend, but no dependency audit step. Both are reasonable first contributions if you want one.

## What's not built from the original plan

- Bootstrap confidence intervals on run comparisons (see Orchestrator section above).
- LLM-judge pairwise comparison and position-bias mitigation (see Metrics section above).
- Response security headers and CI dependency audits (see Security section above).
- A Dockerfile / docker-compose setup — Doc 2's target repo layout included one; running from source is currently the only path.

None of these block the five-minute first run. They're the honest list of where the docs you might read elsewhere in this repo describe more than what's currently running.
