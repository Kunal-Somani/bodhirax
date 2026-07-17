# bodhirax

A local-first studio for testing and comparing LLM prompts — free, runs on your machine.

![demo](docs/demo.gif)

## Why

You change a prompt or swap a model and behavior shifts. The usual way to check is running it a few times and eyeballing the output. bodhirax makes "did this get better or worse?" a repeatable, visual answer, without sending your prompts or API keys to anyone.

## How it's different

| | Code-first (Promptfoo, DeepEval) | SaaS (Confident AI, Braintrust) | bodhirax |
|---|---|---|---|
| Visual UI | No | Yes | Yes |
| Runs locally | Partial | No | Yes |
| Free | Yes | No | Yes |
| Data stays on your machine | Yes | No | Yes |
| Works with local models | Partial | Partial | Yes |

## Quickstart

Needs Python 3.12+, Node 22+, and [Ollama](https://ollama.com) if you want the zero-key path (any of OpenAI/Anthropic/Groq/Hugging Face also works — see [docs/providers.md](docs/providers.md)).

```bash
git clone https://github.com/Kunal-Somani/bodhirax.git
cd bodhirax

# backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 &
cd ..

# frontend
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000/prompts`, click **Load example** under sentiment, extraction, or summarization — that creates a real prompt, a real dataset, and test cases for you. Go to `/runs/new`, pick the prompt, the dataset it just loaded, the `ollama` provider, and whatever model you've pulled (`ollama pull llama3` if you haven't pulled one yet). Start the run and watch it complete on `/runs/[id]`.

To use a paid provider instead of Ollama, set a key once via the API:
`curl -X POST localhost:8000/api/providers/openai/key -d '{"key":"sk-..."}'`
(swap `openai` for `anthropic`/`groq`/`huggingface`). See [docs/providers.md](docs/providers.md) for details. There's no Settings UI for this yet — the API call is the only way in.

That whole loop — clone to a finished run — takes under five minutes with no API key at all.

## Architecture

```mermaid
graph LR
    U[You] --> UI[bodhirax UI]
    UI --> API[Local server]
    API --> ENG[Eval orchestrator]
    ENG --> LOCAL[Ollama · local models]
    ENG --> CLOUD[OpenAI / Anthropic / Groq / HF]
    ENG --> M[Metric engine]
    API --> DB[(SQLite · on your machine)]
```

Full internal architecture, data model, and route list: [docs/architecture.md](docs/architecture.md).

## Metrics

- **exact** — does the output match the expected string, after normalizing case and whitespace.
- **fuzzy** — Levenshtein similarity, tolerates small wording differences.
- **embedding** — local sentence-embedding cosine similarity, for "means the same thing."
- **llm_judge** — a model scores the output 1–5 against a rubric. The only metric that costs inference.

Full methodology and the LLM-judge bias notes: [docs/metrics.md](docs/metrics.md).

## Providers

Ollama (free, local), OpenAI, Anthropic, Groq. Keys are stored locally and never logged or returned by the API.

Hugging Face (experimental — classic Inference API; verify model availability)

Setup for each: [docs/providers.md](docs/providers.md).

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) covers dev setup, code rules, and how to add a provider or metric — both are deliberately one file each.

## Security

Local-first by design: the backend binds to `127.0.0.1`, and nothing leaves your machine except a request to the specific provider you configured. Details and how to report a vulnerability: [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
