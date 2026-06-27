# Phaos — Evaluation Methodology

> Document 5 of 8. The methodology behind the metric engine. This is where your AI/LLM depth shows — read it, understand it, and you'll be able to defend Phaos's eval approach in any interview.

---

## 1. Why methodology matters

Anyone can call `output == expected` and call it an eval. What separates a serious tool from a toy is acknowledging that LLM outputs are non-deterministic, that "correct" is often fuzzy, and that a difference between two scores might be noise rather than signal. Phaos's credibility — and your interview story — rests on getting this right.

## 2. The metric taxonomy

Phaos metrics fall into three tiers, by how much they cost and how much judgment they encode.

**Tier 1 — Deterministic (free, fast, brittle)**
- **exact**: normalized string equality. Useful only when there's a single canonical answer (classification labels, structured extraction with fixed keys). Normalization: lowercase, strip whitespace, collapse internal spaces.
- **fuzzy**: normalized Levenshtein ratio via rapidfuzz. Tolerates minor variation (punctuation, casing, small rewording). Good for short factual answers.

Use these when the expected output is short and canonical. They break down on anything open-ended.

**Tier 2 — Semantic (free, fast, local)**
- **embedding_sim**: cosine similarity between local sentence-transformer embeddings of output and expected. Captures "means the same thing" rather than "is the same string." Runs entirely on-device with `all-MiniLM-L6-v2` — no API cost. The key free-path metric for open-ended tasks.

Threshold guidance for the UI: >0.85 strong match, 0.7–0.85 partial, <0.7 likely divergent. These are defaults the user can tune.

**Tier 3 — Judged (costs inference, most flexible)**
- **llm_judge**: sends the output, the expected output (if any), and a rubric to a model, asks for a 1–5 score with a one-line justification. This is the only metric that consumes a paid call (unless judged by a local Ollama model — offer that as the free judge option). Clearly labeled in the UI as the cost-bearing metric.

LLM-as-judge is powerful but has known failure modes you must handle and be able to discuss:
- **Position bias**: judges favor the first option in pairwise comparisons. Mitigation: when comparing two outputs, run both orderings and average.
- **Verbosity bias**: judges favor longer answers. Mitigation: instruct the rubric to score on correctness, not length.
- **Self-preference**: a model judges its own outputs more favorably. Mitigation: let the user pick a different judge model than the one under test, and surface a warning when they're the same.
- **Score clustering**: judges overuse 3s and 4s. Mitigation: a rubric with concrete anchors for each score level.

## 3. Aggregate scoring and the statistical-significance story

This is the single most impressive thing you can build into V1's design (even if the full version lands in V2), and the thing most competing tools skip.

When a user compares Run A and Run B, the naive view is "A averaged 0.82, B averaged 0.85, so B is better." But with, say, 20 test cases and noisy outputs, that 0.03 difference may be meaningless.

Phaos should compute and display **bootstrap confidence intervals** on each run's aggregate metric:
1. Resample the per-case scores with replacement many times (e.g. 1,000 iterations).
2. Compute the mean of each resample.
3. The 2.5th and 97.5th percentiles give a 95% confidence interval.
4. If A's and B's intervals overlap heavily, tell the user the difference is **not statistically distinguishable** — don't let them chase noise.

In the UI this becomes a simple, honest signal: "B scored higher, but the difference is within noise — add more test cases to be sure." That sentence is worth more than a hundred features. It's also a textbook interview talking point about evaluation rigor.

## 4. The diff view methodology

Side-by-side comparison aligns runs by `test_case_id` and classifies each case per metric:
- **improved**: metric score went up beyond a small epsilon
- **regressed**: score dropped beyond epsilon
- **same**: within epsilon
- **new error / fixed error**: a case that newly failed or newly succeeded

The epsilon prevents flagging trivial floating-point wiggle as a change. Default epsilon is metric-specific (larger for llm_judge which is coarse, smaller for embedding_sim).

## 5. Handling non-determinism

LLMs produce different outputs for the same input. Phaos addresses this honestly:
- The cache means a given (prompt, input, model, params) returns a stable cached output within a run, so a single run is internally consistent.
- For users who want to measure variance, a future option: run each case N times and report mean + spread. Design the schema to allow multiple results per (run, test_case) so this is addable without migration pain.
- Always show the temperature/params used in a run, since they directly affect variance.

## 6. What to be able to say in an interview

- "I built a tiered metric system — deterministic, semantic, and judged — so users pick the right tool for their task instead of forcing string equality on open-ended outputs."
- "Embedding similarity runs locally so the free path has a real semantic metric, not just string matching."
- "I handle the known LLM-judge biases — position, verbosity, self-preference — with order-swapping, length-neutral rubrics, and judge-model warnings."
- "I compute bootstrap confidence intervals on aggregate scores so users don't chase differences that are statistically noise."
- "The cache is content-addressable, so iterating on a metric definition costs zero inference."

Each of those is a sentence that makes a senior interviewer lean in.
