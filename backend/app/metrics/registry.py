import inspect
from collections.abc import Callable

from app.metrics.embedding import embedding
from app.metrics.exact import exact
from app.metrics.fuzzy import fuzzy
from app.metrics.llm_judge import llm_judge

METRICS: dict[str, Callable] = {
    "exact": exact,
    "fuzzy": fuzzy,
    "embedding": embedding,
    "llm_judge": llm_judge,
}


async def run_metrics(
    raw_output: str, expected_output: str | None, enabled: list[str], ctx: dict
) -> dict[str, float]:
    scores: dict[str, float] = {}

    for name in enabled:
        metric_fn = METRICS.get(name)
        if metric_fn is None:
            raise ValueError(f"unknown metric: {name}")

        result = metric_fn(raw_output, expected_output, ctx)
        if inspect.isawaitable(result):
            result = await result

        scores[name] = result

    return scores
