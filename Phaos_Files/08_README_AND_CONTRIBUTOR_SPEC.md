# Phaos — README & Contributor Spec

> Document 8 of 8. The template and rules for the public-facing documentation. The README is the single most important file for stars — more people read it than run the code.

---

## 1. README rules

- Concise and formal. No marketing language, no emoji-stuffing, no "blazingly fast."
- Demo GIF first, above everything except the title and one-line description.
- A reader should understand what Phaos is, why it exists, and how to run it within 30 seconds of scrolling.
- Every claim is something the code actually does. No aspirational features listed as present.
- No AI-tell phrasing. Banned: "leverage", "utilize", "robust", "seamless", "cutting-edge", "empower", "in today's world", "game-changer".

## 2. README structure (target)

```markdown
# [Name]

One sentence: a local-first, visual studio for testing and comparing LLM prompts and agents — free, runs on your machine.

![demo](docs/demo.gif)

## Why

Two sentences on the pain: changing a prompt or model shifts behavior, and the only
way most people check is manual spot-checking. Phaos makes "did this get better or
worse?" a visual, repeatable answer — without sending your prompts or keys to anyone.

## How it's different

| | Code-first (Promptfoo, DeepEval) | SaaS (Confident AI, Braintrust) | Phaos |
|---|---|---|---|
| Visual UI | No | Yes | Yes |
| Runs locally | Partial | No | Yes |
| Free | Yes | No | Yes |
| Data stays on your machine | Yes | No | Yes |
| Works with local models | Partial | Partial | Yes |

## Quickstart

(the literal commands — clone, up, open, load example, run — that produce a result
in under 5 minutes with zero paid keys via Ollama)

## Architecture

(mermaid graph — the one from Doc 2)

## Metrics

(one-line each: exact, fuzzy, embedding similarity, LLM-as-judge — link to docs/metrics.md)

## Providers

(list: Ollama, OpenAI, Anthropic, Hugging Face, Groq — link to docs/providers.md)

## Contributing

(link to CONTRIBUTING.md)

## Security

(one line on local-first + link to SECURITY.md)

## License

MIT
```

## 3. The mermaid graph for the README

Use a clean, readable version (not the full internal one from Doc 2):

```mermaid
graph LR
    U[You] --> UI[Studio UI]
    UI --> API[Local Server]
    API --> ENG[Eval Engine]
    ENG --> LOCAL[Ollama · local models]
    ENG --> CLOUD[OpenAI / Anthropic / HF / Groq]
    ENG --> M[Metric Engine]
    API --> DB[(SQLite · on your machine)]
```

## 4. CONTRIBUTING.md essentials

- How to set up a dev environment (the same quickstart plus test commands).
- The code rules from the Agent Constitution (Doc 3) — minimal comments, typed, no AI-tell phrasing — stated for human contributors too.
- How to add a provider (one file in `providers/`, register in factory) — make this easy, it's a natural first contribution.
- How to add a metric (one function, register in registry) — also a great first contribution.
- The PR process: tests pass, one focused change per PR.
- A "good first issue" pointer.

## 5. docs/ folder

- `docs/metrics.md` — the methodology from Doc 5, written for users: when to use each metric, what the scores mean, the LLM-judge bias notes.
- `docs/providers.md` — how to configure each provider, where keys are stored, which are free.
- `docs/demo.gif` — the launch demo.
- `docs/architecture.md` — the full internal architecture (Doc 2) for contributors.

## 6. SECURITY.md essentials

- The local-first guarantee stated plainly.
- How to report a vulnerability (email or private GitHub advisory).
- A response-time commitment.
- Credit for reporters.

## 7. Commit message style

- Imperative mood, lowercase, concise: "add groq provider", "fix cache key collision on params", "handle ollama connection refused".
- No AI-generated verbosity. No "This commit refactors and enhances...".
- One logical change per commit where practical.

## 8. The anti-AI-tell rule (applies to everything public)

Every public artifact — README, docs, commit messages, issue replies, the launch posts — must read as written by a person who ships software. The fastest way a project loses credibility with the developer audience is documentation that reads like it was generated. Specific tells to avoid: tricolon overuse ("fast, simple, and powerful"), empty superlatives, hed/over-explaining, perfectly balanced bullet lists where real ones would be uneven, and the banned word list above. When in doubt, write it shorter and plainer.
