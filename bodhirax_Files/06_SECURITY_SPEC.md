# Phaos — Security Specification

> Document 6 of 8. The security model. Local-first is both the product's promise and its security foundation. This is your #3 interview priority — own it.

---

## 1. Threat model

Phaos runs on a user's own machine and handles two sensitive things: the user's prompts/data (which may be proprietary) and the user's API keys (which have real monetary value). The threats we design against:

1. **Key leakage** — an API key ending up somewhere it shouldn't (logs, network, another provider, a committed file).
2. **Data exfiltration** — the user's prompts or test data being sent anywhere they didn't intend.
3. **Local exposure** — the local server being reachable by other machines on the network without the user realizing.
4. **Injection through model output** — a model returning content that, when rendered or processed, executes or corrupts.
5. **Supply-chain risk** — a malicious dependency.

We explicitly do NOT defend against a fully compromised host (if the attacker owns the machine, all bets are off) — that's out of scope and honest to say so.

## 2. The core guarantee: local-first

Everything that matters stays on the machine. This is not a feature, it's the architecture.

- The backend binds to `127.0.0.1` by default. It is not reachable from other machines unless the user explicitly sets `HOST=0.0.0.0` and is warned that doing so exposes their keys and data on the network.
- No data is sent to any server except the specific model provider a request targets. A prompt sent to OpenAI goes to OpenAI and nowhere else. A prompt evaluated on Ollama never leaves the machine at all.
- No telemetry by default. No analytics, no phone-home, no usage tracking. If ever added, strictly opt-in with a clear disclosure, and never includes prompt or data content.

## 3. API key handling

- Keys live in `~/.phaos/config.json` with file permissions `0600` (owner read/write only). The directory is `0700`.
- Keys are never written to logs. The logger has a redaction step that masks anything matching key patterns (`sk-`, `hf_`, etc.) before output.
- Keys are never returned by any API endpoint. `GET /api/providers` reports whether a provider is *configured* (boolean), never the key value.
- Each key is sent only to its owning provider. The provider factory enforces this — an OpenAI key can only be used by the OpenAI adapter.
- Keys are never included in error messages surfaced to the UI.

## 4. Input validation

- Every API endpoint validates its input with Pydantic models. No raw dict parsing.
- All database access uses parameterized queries. No string interpolation into SQL, ever. This is enforced in review.
- File uploads (dataset CSV/JSON import) are size-capped and parsed defensively — malformed rows are rejected with a clear error, not crashed on.

## 5. Treating model output as untrusted

Model output is untrusted input, even though the user requested it. A model can be prompt-injected to emit malicious content.

- Output rendered in the UI is escaped, never injected as HTML or executed.
- Output is never `eval`'d or executed as code. Phaos evaluates text; it does not run model-generated code (that's a different, more dangerous category of tool, and out of scope).
- The LLM-judge parses model output looking for a score; parsing is defensive (extract a number from a constrained format, reject anything unparseable rather than trusting free text).
- JSON extraction from model responses strips code fences and validates against an expected shape before use.

## 6. Network security

- Outbound provider calls use HTTPS with certificate verification on (never disabled).
- Outbound requests go only to known provider endpoints, configured per adapter — not to arbitrary URLs derived from model output.
- Timeouts on every outbound call so a hung provider can't hang the server.

## 7. Supply chain

- Dependencies are pinned in `requirements.txt` and `package-lock.json`.
- CI runs `pip-audit` (Python) and `npm audit` (Node) to flag known-vulnerable dependencies.
- New dependencies are added deliberately, not casually — each one is attack surface.

## 8. Security headers (when the UI is served)

The backend sets, on every response:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- A restrictive CORS policy allowing only the local frontend origin.

## 9. What to say in an interview

- "Phaos is local-first by design — the backend binds to localhost, and user keys and data never touch any server except the model provider the user chose. That's the security model and the product promise in one."
- "API keys live in a 0600 config file, are redacted from logs, are never returned by any endpoint, and each key can only be used by its owning provider."
- "I treat model output as untrusted input — it's escaped in the UI, never executed, and parsed defensively when I need structure from it."
- "CI runs dependency audits on both the Python and Node sides; every dependency is treated as attack surface."

## 10. Responsible disclosure

Ship a `SECURITY.md` that tells people how to report a vulnerability (an email or a private advisory), commits to a response window, and credits reporters. Open-source security tools that take disclosure seriously earn trust — and the AI tooling space in 2026 is acutely aware of supply-chain and injection risk, so this signals maturity.
