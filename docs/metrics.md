# Metrics

bodhirax scores each test case with whichever metrics you turn on for a run. There's no single "accuracy" number that fits every task — pick the metric that matches what "correct" means for your prompt.

## exact

1.0 if the output matches the expected output after lowercasing, stripping whitespace, and collapsing internal spaces. 0.0 otherwise.

Use it for classification labels, yes/no answers, or anything with one canonical correct string. It's useless for anything open-ended — a perfectly good summary that's worded differently from your expected output will score 0.0.

## fuzzy

Levenshtein ratio between output and expected output (via `rapidfuzz`), normalized to 0.0–1.0. Tolerates typos, punctuation differences, and minor rewording.

Use it for short factual answers where the wording can vary slightly but the content shouldn't (a date, a name, a one-line extraction). It still breaks down on anything longer than a sentence or two, because edit distance doesn't understand meaning — "the cat sat" and "the dog sat" score close to each other even though they say different things.

## embedding

Cosine similarity between sentence-transformer embeddings (`all-MiniLM-L6-v2`, runs locally, no API cost) of the output and the expected output. Captures "means roughly the same thing" instead of "is the same string."

Rough guide for reading the score:
- above 0.85 — strong match
- 0.7 to 0.85 — partial match, worth a look
- below 0.7 — likely a different answer

These thresholds are a starting point, not a law — tune them against a few cases you've read yourself before trusting them on a whole dataset. This is the metric to reach for on summaries, explanations, or any task where there's more than one acceptable phrasing.

## llm_judge

Sends the output, the expected output, and a rubric to a model you pick, and asks for a 1–5 score. bodhirax parses the score out of the response and normalizes it to 0.0–1.0. This is the only metric that costs inference — point it at a local Ollama model if you want zero cost, or a paid model if you want a stronger judge.

LLM judges have known failure modes. Worth knowing before you trust one:

- **They favor longer answers.** A verbose, padded response can outscore a correct, terse one. Write your rubric to explicitly say "score on correctness, not length."
- **A model judging its own output tends to score it generously.** If you're testing GPT-4o, don't also judge with GPT-4o — pick a different model as the judge, or at least know the score is inflated.
- **Scores cluster in the middle.** Judges default to 3s and 4s when uncertain instead of using the full range. A rubric with concrete examples at each score level helps, but don't expect a judge to behave like a strict grader.
- **Order matters in side-by-side comparisons.** If you're asking a judge to pick between two outputs, which one comes first in the prompt biases the result. bodhirax's judge scores one output at a time against a rubric rather than doing pairwise comparison, which avoids this specific problem — but it's worth knowing about if you build your own judging prompts.

None of this means LLM-as-judge is unreliable — it's the most flexible metric for open-ended tasks where there's no string to match against. It means treat a single judge score as a signal, not a verdict, especially on a small number of cases.

## Picking a metric

Short version: classification and structured extraction → `exact`. Short factual answers → `fuzzy`. Anything longer and open-ended → `embedding`, and add `llm_judge` if you want a second opinion or there's no real "expected output" to compare against at all.

You can enable more than one metric on the same run — they're independent and just give you more angles on the same output.
