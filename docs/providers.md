# Providers

bodhirax talks to five model providers. One is free and local, the other four need an API key you already have.

| Provider | Needs a key | Notes |
|---|---|---|
| Ollama | No | Runs on your machine. Install separately. |
| OpenAI | Yes | |
| Anthropic | Yes | |
| Groq | Yes | Has a free tier. |
| Hugging Face | Yes | Has a free tier (Inference API). |

## Ollama (the free path)

bodhirax doesn't bundle Ollama — install it yourself from [ollama.com](https://ollama.com), then:

```bash
ollama serve
ollama pull llama3
```

bodhirax talks to it at `http://localhost:11434`. No key, no setup in the app — if `ollama serve` is running and you've pulled a model, the Providers page shows it as configured and lists your pulled models.

## OpenAI, Anthropic, Groq, Hugging Face

Open the Providers page in the app and paste your key in for the provider you want. Or set it directly via the API:

```bash
curl -X POST http://localhost:8000/api/providers/openai/key \
  -H "Content-Type: application/json" \
  -d '{"key": "sk-..."}'
```

Same pattern for `anthropic`, `groq`, `huggingface` — swap the provider name in the URL and the key format.

## Where keys are stored

`~/.bodhirax/config.json`, created with `0600` permissions (only your user can read or write it; the parent directory `~/.bodhirax` is `0700`). Keys never leave your machine except in the one request you intentionally send to that provider — bodhirax doesn't proxy them anywhere else, log them, or return them from any API endpoint. `GET /api/providers` tells you whether a provider is configured, never the key value.

If you want a key gone, delete it from `config.json` directly, or overwrite it with a new one through the same endpoint.
