import pytest

from app.metrics.exact import exact
from app.metrics.fuzzy import fuzzy
from app.metrics.registry import METRICS, run_metrics


def test_exact_match() -> None:
    assert exact("The answer is 42", "The answer is 42", {}) == 1.0


def test_exact_match_normalizes_whitespace_and_case() -> None:
    assert exact("  The Answer IS 42  ", "the answer is 42", {}) == 1.0


def test_exact_mismatch() -> None:
    assert exact("42", "43", {}) == 0.0


def test_exact_no_expected_output() -> None:
    assert exact("42", None, {}) == 0.0


def test_fuzzy_identical_strings() -> None:
    assert fuzzy("hello world", "hello world", {}) == 1.0


def test_fuzzy_partial_match_is_between_zero_and_one() -> None:
    score = fuzzy("hello world", "hello there", {})
    assert 0.0 < score < 1.0


def test_fuzzy_no_expected_output() -> None:
    assert fuzzy("hello", None, {}) == 0.0


def test_embedding_metric_is_registered() -> None:
    assert "embedding" in METRICS


def test_llm_judge_is_registered() -> None:
    assert "llm_judge" in METRICS


class _StubJudgeProvider:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls: list[tuple[str, dict]] = []

    async def complete(self, prompt: str, params: dict) -> str:
        self.calls.append((prompt, params))
        return self.response


@pytest.mark.asyncio
async def test_llm_judge_scores_response() -> None:
    provider = _StubJudgeProvider("4 - close match in meaning")
    ctx = {"judge_provider": provider, "judge_model": "gpt-4o-mini"}

    score = await run_metrics("the cat sat", "a cat was sitting", ["llm_judge"], ctx)

    assert score["llm_judge"] == pytest.approx(0.75)
    assert provider.calls[0][1] == {"model": "gpt-4o-mini"}


@pytest.mark.asyncio
async def test_llm_judge_missing_provider_raises() -> None:
    with pytest.raises(ValueError, match="judge_provider"):
        await run_metrics("x", "y", ["llm_judge"], {})


@pytest.mark.asyncio
async def test_llm_judge_unparseable_response_raises() -> None:
    provider = _StubJudgeProvider("no score here")
    ctx = {"judge_provider": provider, "judge_model": "gpt-4o-mini"}

    with pytest.raises(ValueError, match="couldn't parse"):
        await run_metrics("x", "y", ["llm_judge"], ctx)


@pytest.mark.asyncio
async def test_run_metrics_combines_sync_and_async_metrics() -> None:
    provider = _StubJudgeProvider("5 - perfect")
    ctx = {"judge_provider": provider, "judge_model": "gpt-4o-mini"}

    scores = await run_metrics("hello", "hello", ["exact", "fuzzy", "llm_judge"], ctx)

    assert scores["exact"] == 1.0
    assert scores["fuzzy"] == 1.0
    assert scores["llm_judge"] == 1.0


@pytest.mark.asyncio
async def test_run_metrics_unknown_metric_raises() -> None:
    with pytest.raises(ValueError, match="unknown metric"):
        await run_metrics("x", "y", ["not_a_real_metric"], {})
