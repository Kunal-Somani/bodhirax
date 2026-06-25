# Phaos — Execution Roadmap

> Document 4 of 8. The build plan, broken into phases and chunked agent prompts. Each prompt is scoped to stay under context limits. Prepend the Agent Constitution (Doc 3) to every prompt.

---

## How to work through this

Work phase by phase. Inside each phase, run the prompts in order. After each prompt, verify the code runs before moving on. Commit after each working prompt with a clear message. Do not batch multiple prompts into one agent turn — that's how agents lose context and produce broken half-states.

Since you're upgrading the existing Phaos repo rather than starting fresh, Phase 0 is a clean teardown of the profiler-specific code while keeping the reusable infrastructure.

---

## Phase 0 — Teardown & foundation (keep the plumbing, remove the profiler)

**Prompt 0.1 — Strip profiler-specific code**
```
We are repurposing this repo from a CSV dataset profiler into an LLM evaluation studio.
Keep all reusable infrastructure. Remove only the profiler-specific domain code.

DELETE these backend files:
- app/services/profiler.py
- app/services/summariser.py
- app/routes/profile.py
- app/routes/metrics.py (the prometheus one — we'll add a real one later)

KEEP and we will reuse: app/main.py, app/config.py, app/db.py, app/logger.py,
app/limiter.py, app/middleware/auth.py, the SSE streaming pattern, the FastAPI structure.

DELETE these frontend files:
- components/DatasetForm.tsx
- app/profile/ (entire directory)
- any profiler-specific components

KEEP: the app shell, layout.tsx, lib/api.ts (we'll rewrite its contents),
lib/utils.ts, lib/providers.tsx, the ui/ component library, LogStream.tsx (reusable for run progress).

After deleting, fix any now-broken imports so the app still starts (it will have no real
routes yet, that's fine). Confirm uvicorn boots and the frontend compiles.
```

**Prompt 0.2 — New config and data model**
```
Set up the config and database for Phaos the eval studio.

1. Rewrite app/config.py Settings to include:
   - HOST: str = "127.0.0.1"   (local-first default)
   - PORT: int = 8000
   - DATABASE_PATH: str = "helix.db"
   - LOG_LEVEL, ENVIRONMENT (keep)
   - Remove all profiler/HF/Turso/MY_SECRET fields
   - API keys are NOT in settings — they live in ~/.phaos/config.json, loaded separately

2. Rewrite app/db.py with these tables (use the existing connection pattern):
   prompts(id, name, created_at)
   prompt_versions(id, prompt_id, version_number, template, variables_json, created_at, note)
   datasets(id, name, created_at)
   test_cases(id, dataset_id, input_vars_json, expected_output, created_at)
   runs(id, prompt_version_id, dataset_id, provider, model, params_json, status, created_at, completed_at, error)
   results(id, run_id, test_case_id, raw_output, metrics_json, latency_ms, cached, error)
   Use parameterized queries everywhere. init_db() creates tables idempotently.

3. Create app/keystore.py:
   Functions to read/write ~/.phaos/config.json with 0600 permissions.
   get_key(provider) -> str | None, set_key(provider, key), list_providers().
```

## Phase 1 — Provider layer & the free path

**Prompt 1.1 — Provider abstraction + Ollama**
```
Create the provider abstraction. Reference the Agent Constitution.

1. Create app/providers/base.py:
   A Provider protocol with async complete(prompt, params) -> str
   and optional async embed(text) -> list[float].

2. Create app/providers/ollama.py:
   OllamaProvider using httpx to call http://localhost:11434/api/generate.
   No API key needed. Handle connection errors with a clear message telling the
   user to start Ollama / pull a model.

3. Create app/providers/factory.py:
   get_provider(name: str) -> Provider, reading keys from keystore where needed.
   For now only register ollama.

4. Create app/routes/providers.py:
   GET /api/providers — list available providers and whether each is configured
   POST /api/providers/{name}/key — set a key for a provider (stored locally)
   GET /api/providers/{name}/models — list models (for ollama, query the local API)
```

**Prompt 1.2 — API providers**
```
Add the remaining provider adapters. Each is one file in app/providers/.

- openai.py — OpenAIProvider, chat completions, key from keystore
- anthropic.py — AnthropicProvider, messages API, key from keystore
- huggingface.py — HuggingFaceProvider, inference API, key from keystore
- groq.py — GroqProvider (free tier, fast), key from keystore

Each handles auth errors with a clear message and 429 rate-limit errors by raising
a typed RateLimitError the orchestrator can catch. Register all of them in factory.py.
```

## Phase 2 — The eval engine

**Prompt 2.1 — Cache and metric engine**
```
1. Create app/cache.py:
   Content-addressable response cache. Key = sha256(template + input_vars_json + model + params_json).
   Store in a cache table (add to db.py): cache(key, response, created_at).
   get(key) -> str | None, set(key, response).

2. Create app/metrics/ with one file per metric and a registry:
   - exact.py: 1.0 if normalized strings equal else 0.0
   - fuzzy.py: normalized Levenshtein ratio (use rapidfuzz)
   - embedding.py: cosine similarity via sentence-transformers (local model
     all-MiniLM-L6-v2), lazy-loaded so startup stays fast
   - llm_judge.py: send output+expected+rubric to a provider, parse 1-5 score
   - registry.py: name -> metric function mapping; run_metrics(output, expected, enabled, ctx) -> dict

   Each metric: (raw_output, expected_output, context) -> float.
   Add rapidfuzz and sentence-transformers to requirements.txt.
```

**Prompt 2.2 — The orchestrator**
```
Create app/orchestrator.py — the core eval engine. This is the most important file.

run_evaluation(run_id, prompt_version, test_cases, provider_name, model, params, enabled_metrics):
- Mark run 'running' in db
- Build one coroutine per test case that:
    renders template with case input_vars,
    checks cache, calls provider if miss (store in cache),
    records latency, runs enabled metrics, writes a results row,
    pushes an SSE progress event
- Execute all coroutines through asyncio.Semaphore (concurrency from a per-provider config;
  ollama high, rate-limited APIs lower)
- Wrap provider calls in tenacity retry: exponential backoff on RateLimitError + transient errors
- One case failing must NOT abort the run — record its error in its results row, continue
- When done, mark run 'completed' with summary stats, emit final SSE event

Expose enqueue_run(...) that creates the asyncio task (reuse the pattern from the old worker).
Keep an in-memory progress buffer per run for the SSE stream (reuse the old streaming approach).
```

**Prompt 2.3 — Run routes + SSE**
```
Create app/routes/runs.py:
- POST /api/runs — create a run (prompt_version_id, dataset_id, provider, model, params, metrics),
  enqueue it, return run_id with 202
- GET /api/runs — list recent runs with summary stats
- GET /api/runs/{id} — full run with all results
- GET /api/runs/{id}/stream — SSE progress (reuse the existing streaming pattern)
- GET /api/runs/compare?a={id}&b={id} — return both runs' results aligned by test_case_id
  with a per-case delta (improved / regressed / same) for each metric

Register the router in main.py. Also create prompts.py and datasets.py routes with
standard CRUD (create prompt, add version, list versions; create dataset, add/list test cases).
```

## Phase 3 — The studio UI

**Prompt 3.1 — API client + prompt editor**
```
Rewrite frontend/lib/api.ts with typed fetch functions and types for the new model
(Prompt, PromptVersion, Dataset, TestCase, Run, Result, Provider). API_BASE = "" so calls
go through the Next.js proxy (keep the rewrites in next.config.mjs pointing /api and /health
at the backend).

Build frontend/app/prompts/page.tsx and a PromptEditor component:
- list prompts, create a prompt
- edit a prompt's template with {{variable}} syntax, detect variables automatically
- save as a new version with an optional note
- show version history
Use the existing shadcn components and dark theme.
```

**Prompt 3.2 — Dataset builder + run launcher**
```
Build the dataset UI and run launcher.

frontend/app/datasets/page.tsx + DatasetTable component:
- create a dataset, add test cases (input vars as key-value, optional expected output)
- editable table, delete rows, import from CSV/JSON

A RunLauncher component (on the prompt or a dedicated /runs/new page):
- pick a prompt version, a dataset, a provider, a model (fetched from the provider),
  params (temperature, max tokens), and which metrics to enable
- start the run, navigate to the live run view
```

**Prompt 3.3 — Live run view + comparison + dashboard**
```
Build the three result views.

1. frontend/app/runs/[id]/page.tsx — live run view:
   - poll GET /api/runs/{id} every 2s while running
   - show the SSE progress stream (reuse LogStream)
   - per-case results table: input, output, metric scores, latency, error
   - summary cards: avg of each metric, total cost/latency, pass rate

2. frontend/app/runs/compare/page.tsx — side-by-side comparison:
   - pick two runs, fetch the compare endpoint
   - aligned table showing case-by-case: output A vs output B, metric deltas
   - color: green improved, red regressed, grey same
   - a diff highlight on the text outputs

3. frontend/app/page.tsx — regression dashboard (the landing page):
   - hero explaining what Phaos does
   - recent runs with their headline metric
   - a line chart (recharts) of a chosen metric over time across runs, flagging drops
```

## Phase 4 — Polish, examples, ship

**Prompt 4.1 — Example content for the 5-minute demo**
```
Create examples/ with ready-to-load content so a new user gets a win immediately:
- examples/sentiment/ : a prompt that classifies sentiment + a 20-case dataset with expected labels
- examples/summarization/ : a summarization prompt + 10 cases
- examples/extraction/ : a JSON-extraction prompt + 10 cases
Add a "Load example" button on the empty-state of the prompts and datasets pages that
seeds one of these so the user can run an eval without writing anything.
```

**Prompt 4.2 — Real health/metrics, tests, Docker**
```
1. Create app/routes/health.py: GET /health returning status + version.
2. Add a real GET /api/stats: total runs, total prompts, total test cases run.
3. Write tests: provider factory, each metric, the cache, the orchestrator (with a mock provider),
   and the run routes (with the test client). Use a temp SQLite db per test.
4. Update backend/Dockerfile (python:3.12-slim) and docker-compose.yml for local dev
   (backend + frontend + an optional ollama service).
5. Update CI to run the tests and the frontend build.
```

**Prompt 4.3 — README + docs (see Doc 8)**
```
Write the README following Document 8 (Contributor & README spec). Concise, formal,
mermaid architecture graph, 5-minute quickstart, no AI-tell language. Add a CONTRIBUTING.md
and a docs/ folder with a metrics explanation and a provider setup guide.
```

---

## Timeline at 40 hrs/week

- Phase 0: 3-4 days
- Phase 1: 4-5 days
- Phase 2: 1.5 weeks (the engine is the hard part)
- Phase 3: 1.5-2 weeks (UI is large)
- Phase 4: 1 week
- Launch + iteration: ongoing

Roughly 6-7 weeks to a launchable V1. Then launch (Doc 7) and iterate based on real user issues.
