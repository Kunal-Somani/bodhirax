# Phaos — Vision & Product Requirements

> Document 1 of 8. The single source of truth for what Phaos is, who it serves, and what V1 must do.

---

## 1. The problem

Anyone building with an LLM hits the same wall every week: they change a prompt, swap a model, or update a system message, and behavior shifts. Better or worse? Today the answer is manual spot-checking — run it a few times, eyeball the output, ship and hope. This is true for solo developers, prompt engineers, ML teams, and the growing class of non-technical people building with AI.

The tools that solve this fall into two camps, and both leave a gap:

- **Code-first frameworks** (Promptfoo, DeepEval, LLMQ) — powerful, but require living in the terminal, writing YAML or Python, and reading JSON output. Inaccessible to anyone who isn't an engineer, and slow even for engineers doing quick iteration.
- **Visual SaaS platforms** (Confident AI, Braintrust) — accessible and polished, but paid, cloud-hosted, and they require sending your prompts and data to a third-party server. A non-starter for privacy-sensitive work and for anyone who doesn't want a vendor account.

Nobody owns the intersection: **visual, local-first, and free.**

## 2. The product

Phaos is a local-first studio for testing, comparing, and tracking LLM prompts and agents. It runs entirely on the user's machine, works with any model (local via Ollama or any API key they already hold), and presents everything through a visual interface that a non-engineer can use — while remaining powerful enough for an ML engineer to wire into CI.

The core loop: define test cases once, then every time a prompt or model changes, run all cases, see results side-by-side, and get an immediate, visual answer to "did this get better or worse?"

## 3. Who it's for

The wedge is developers and prompt engineers — they feel the pain most acutely and they are the people who star repositories. But because Phaos is visual rather than code-first, it widens naturally to:

- Prompt engineers iterating on production prompts
- PMs and domain experts who write prompts but don't code
- Researchers comparing model behavior
- Non-technical builders using AI for personal and professional work

The narrow entry point (developers) is the adoption engine. The visual interface is the expansion path to a broad audience. We do not try to serve everyone on day one; we earn the broad audience by first being indispensable to a sharp one.

## 4. What makes it different (the defensible wedge)

| Dimension | Code-first tools | SaaS platforms | Phaos |
| :--- | :--- | :--- | :--- |
| Visual UI | No | Yes | Yes |
| Runs locally | Partial | No | Yes |
| Free | Yes | No | Yes |
| Data stays on machine | Yes | No | Yes |
| Non-engineer usable | No | Yes | Yes |
| Works with local models | Partial | Partial | Yes (first-class) |

The single sentence: *Promptfoo and DeepEval, but visual and usable by your whole team — running entirely on your own machine.*

## 5. V1 scope (what ships first)

V1 is deliberately tight. It must do a small number of things excellently rather than many things adequately.

**Must have:**

1. Create and version prompts (a prompt has a name, a template with variables, and a history of versions).
2. Build a test-case dataset (each case = input variables + optional expected output).
3. Connect model providers: Ollama (local), OpenAI, Anthropic, Hugging Face, Groq — via the user's own keys, stored locally.
4. Run an evaluation: execute all test cases against a chosen prompt version and model, concurrently, with rate limiting.
5. Score results with a metric engine: exact match, fuzzy match, embedding similarity, and LLM-as-judge.
6. Compare two runs side-by-side with a diff view that highlights which cases improved, regressed, or stayed the same.
7. A regression dashboard: track a metric over time across runs, flag drops.
8. Stream run progress live (SSE) so the user watches cases complete in real time.
9. Persist everything locally (SQLite) so history survives restarts.

**Explicitly out of scope for V1 (deferred to later):**

- Multi-user / team accounts (it's local-first; collaboration via shared config files or git, not a server)
- Agent trace evaluation (multi-step tool-calling agents) — V2
- Hosted cloud version — possibly never, that's the whole point
- Synthetic test-case generation — V2
- A prompt-injection / jailbreak security test suite — V2 (strong candidate, ties into a hot topic)

## 6. Success criteria

**Technical:** A user can go from `git clone` to a completed first evaluation in under five minutes, with zero paid API keys required (using Ollama or a free Groq/HF key).

**Adoption:** 1,000+ GitHub stars within three months of launch. The leading indicators are: a Show HN that reaches the front page, a demo GIF that gets shared, and a steady trickle of issues and PRs (signs of real use).

**Resume/interview:** The candidate can credibly say "I built and shipped an open-source LLM evaluation studio that N people use, here is the architecture, here is how I handled concurrent rate-limited evaluation, here is the metric methodology" — and answer follow-ups in depth.

## 7. Non-negotiable principles

1. **Local-first is sacred.** User prompts, data, and API keys never leave their machine. This is the security story and the trust story. Never add telemetry that violates it without explicit opt-in.
2. **Five-minute first win.** If a new user can't get a result in five minutes, the project fails regardless of how good the internals are.
3. **Free path must be complete.** Every core feature must work with zero paid keys (Ollama + free tiers). Paid models are an option, never a requirement.
4. **Visual is the differentiator, not an afterthought.** The UI is the product. It must be genuinely good, not a thin wrapper over a CLI.
5. **The code must not look machine-generated.** Minimal comments, no AI-tell phrasing in docs, real engineering judgment visible in the structure.
