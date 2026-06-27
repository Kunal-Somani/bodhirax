# Phaos — Technical Architecture

> Document 2 of 8. The system design for V1. Modify as you learn, but change deliberately.

---

## 1. High-level topology

```mermaid
graph TD
    subgraph Client [Next.js Studio · localhost:3000]
        PE[Prompt Editor + versioning]
        DS[Dataset table]
        RUN[Run trigger + live progress]
        CMP[Side-by-side comparison + diff]
        DASH[Regression dashboard]
    end

    subgraph Server [FastAPI · localhost:8000]
        API[REST + SSE endpoints]
        ORCH[Eval orchestrator]
        PROV[Provider abstraction]
        METRIC[Metric engine]
        CACHE[Response cache]
        STORE[SQLite store]
    end

    subgraph Models [Model providers]
        OLLAMA[Ollama · local]
        APIS[OpenAI / Anthropic / HF / Groq]
        EMB[Local embedding model]
    end

    PE --> API
    DS --> API
    RUN --> API
    API --> ORCH
    ORCH --> PROV
    ORCH --> METRIC
    PROV --> CACHE
    PROV --> OLLAMA
    PROV --> APIS
    METRIC --> EMB
    ORCH --> STORE
    ORCH -->|SSE| RUN
    CMP --> API
    DASH --> API
    API --> STORE
```

## 2. Why these choices

| Layer | Technology | Reason |
| :--- | :--- | :--- |
| Frontend | Next.js 14 App Router + shadcn/ui + TanStack Query | Reuses the existing Phaos frontend skeleton; server components, real-time polling, mature component library |
| Backend | FastAPI + uvicorn | Async-native, SSE support, automatic OpenAPI; reuses existing skeleton |
| Concurrency | asyncio + semaphore-bounded task pool | Run many eval cases at once without exhausting provider rate limits |
| Provider layer | Thin async adapters per provider | One interface, many backends; Ollama is first-class so the free path is complete |
| Metric engine | Pure-Python + sentence-transformers (local) | Embedding similarity runs locally so no eval cost; LLM-judge uses whichever model the user already configured |
| Cache | Content-addressable (hash of prompt+input+model+params → response) | Iterate on metrics without re-running inference; a real technique from production eval frameworks |
| Storage | SQLite (local file) | Local-first; zero setup; survives restarts; no hosted DB needed |
| Streaming | Server-Sent Events | Live run progress; already proven in the current codebase |

## 3. Data model

Four core tables.

**prompts** — a named prompt with versioned templates.
```
prompts(id, name, created_at)
prompt_versions(id, prompt_id, version_number, template, variables_json, created_at, note)
```

**datasets** — collections of test cases.
```
datasets(id, name, created_at)
test_cases(id, dataset_id, input_vars_json, expected_output, created_at)
```

**runs** — an evaluation execution.
```
runs(id, prompt_version_id, dataset_id, provider, model, params_json,
     status, created_at, completed_at, error)
```

**results** — per-case outcome within a run.
```
results(id, run_id, test_case_id, raw_output, metrics_json,
        latency_ms, cached, error)
```

`metrics_json` holds the score from each enabled metric for that case, e.g. `{"exact": 0, "embedding_sim": 0.87, "llm_judge": 4}`.

## 4. The eval orchestrator (the heart of the system)

This is the component worth getting right, and the one you'll talk about in interviews.

Flow when a run is triggered:

1. Load the prompt version, the dataset's test cases, and the chosen provider/model/params.
2. Create a `runs` row with status `running`.
3. For each test case, build a coroutine that: renders the prompt template with the case's input vars, checks the cache, calls the provider if uncached, stores the raw output.
4. Execute all coroutines through an `asyncio.Semaphore` bounded to a configurable concurrency limit (default tuned per provider — Ollama can go high, rate-limited APIs lower).
5. As each case completes, run the enabled metrics against its output and the case's expected output, write a `results` row, and push an SSE progress event.
6. When all cases finish, mark the run `completed` and emit a final SSE event with summary stats.

Key engineering details to implement and to be able to explain:

- **Bounded concurrency** prevents hammering rate-limited APIs while still parallelizing aggressively against local models.
- **Per-provider retry with exponential backoff** (tenacity) on 429 and transient errors.
- **Content-addressable caching** keyed on `sha256(template + input_vars + model + params)` means re-running an eval after only changing a metric definition costs zero inference calls.
- **Graceful partial failure** — one case erroring does not abort the run; the error is recorded in that case's `results` row and the run continues.

## 5. The provider abstraction

One async interface:

```
class Provider(Protocol):
    async def complete(self, prompt: str, params: dict) -> str: ...
    async def embed(self, text: str) -> list[float]: ...   # optional
```

Adapters: `OllamaProvider`, `OpenAIProvider`, `AnthropicProvider`, `HuggingFaceProvider`, `GroqProvider`. Each reads its key from local config. Ollama needs no key. The factory selects an adapter by provider name. Adding a new provider is one file.

## 6. The metric engine

Each metric takes `(raw_output, expected_output, context)` and returns a numeric score.

- **exact** — 1.0 if normalized strings match, else 0.0.
- **fuzzy** — normalized Levenshtein ratio (0.0–1.0).
- **embedding_sim** — cosine similarity of local sentence-transformer embeddings of output vs expected (0.0–1.0). Runs on-device, no cost.
- **llm_judge** — sends output + expected (+ a rubric) to the user's configured model, parses a 1–5 score. The one metric that costs inference; clearly labeled as such in the UI.

Metrics are pluggable: a metric is a function registered by name. Adding a custom metric is one function.

A V2 note worth designing for now: include **bootstrap confidence intervals** on aggregate metrics so users know whether a score difference between two runs is statistically meaningful, not noise. This is what separates a serious eval tool from a toy, and it's a strong interview talking point.

## 7. Security posture (local-first)

- API keys live in a local config file (`~/.phaos/config.json`) with `0600` permissions, never sent to any server but the provider the key belongs to.
- No telemetry by default. If analytics are ever added, they are strictly opt-in and documented.
- The backend binds to `127.0.0.1` by default, not `0.0.0.0`, so it is not exposed to the network unless the user explicitly opts in.
- Input validation via Pydantic on every endpoint.
- The LLM-judge and any model output rendered in the UI is treated as untrusted text (escaped, never executed).
- Full detail in Document 6.

## 8. What carries over from the current Phaos codebase

You are not starting from zero. Reuse: the FastAPI app structure, the SSE streaming pattern, the SQLite/db layer, structlog logging, the slowapi rate limiter, the Pydantic settings pattern, the Next.js + shadcn frontend shell, the component library, the providers/QueryClient setup. Repurpose the "job + progress + report" mental model you already debugged into "run + progress + results."

## 9. Repository layout (target)

```
phaos/
├── backend/
│   ├── app/
│   │   ├── providers/        # one adapter per model provider
│   │   ├── metrics/          # one file per metric + registry
│   │   ├── orchestrator.py   # the eval engine
│   │   ├── cache.py          # content-addressable cache
│   │   ├── routes/           # prompts, datasets, runs, providers
│   │   ├── models/           # pydantic schemas
│   │   ├── db.py             # sqlite + migrations
│   │   ├── config.py
│   │   ├── logger.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # next.js studio
├── examples/                 # sample datasets + prompts for the 5-min demo
├── docker-compose.yml
└── README.md
```
