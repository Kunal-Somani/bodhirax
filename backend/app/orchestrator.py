import asyncio
import json
import re
import time

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app import cache, progress
from app.config import settings
from app.db import get_db
from app.logger import log
from app.metrics.registry import run_metrics
from app.models.run import PromptVersion, TestCase
from app.providers.base import Provider, RateLimitError
from app.providers.factory import get_provider

_CONCURRENCY = {
    "ollama": settings.CONCURRENCY_OLLAMA,
    "openai": settings.CONCURRENCY_OPENAI,
    "anthropic": settings.CONCURRENCY_ANTHROPIC,
    "groq": settings.CONCURRENCY_GROQ,
    "huggingface": settings.CONCURRENCY_HUGGINGFACE,
}


def _render_template(template: str, input_vars: dict) -> str:
    def replace(match: re.Match) -> str:
        key = match.group(1).strip()
        if key not in input_vars:
            raise KeyError(f"template variable '{key}' not found in input_vars")
        return str(input_vars[key])

    return re.sub(r"\{\{(.*?)\}\}", replace, template)


def _set_run_status(run_id: int, status: str, error: str | None = None) -> None:
    with get_db() as conn:
        if status == "completed" or error is not None:
            conn.execute(
                "UPDATE runs SET status = ?, completed_at = datetime('now'), error = ? WHERE id = ?",
                (status, error, run_id),
            )
        else:
            conn.execute("UPDATE runs SET status = ? WHERE id = ?", (status, run_id))


def _insert_result(
    run_id: int,
    test_case_id: int,
    raw_output: str | None,
    metrics: dict,
    latency_ms: int | None,
    cached: bool,
    error: str | None,
) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO results (run_id, test_case_id, raw_output, metrics_json, "
            "latency_ms, cached, error) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (run_id, test_case_id, raw_output, json.dumps(metrics), latency_ms, int(cached), error),
        )


@retry(
    retry=retry_if_exception_type((RateLimitError, httpx.TimeoutException)),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def _complete_with_retry(provider: Provider, prompt: str, params: dict) -> str:
    return await provider.complete(prompt, params)


async def _run_case(
    run_id: int,
    test_case: TestCase,
    template: str,
    provider: Provider,
    provider_name: str,
    model: str,
    params: dict,
    enabled_metrics: list[str],
    metric_ctx: dict,
) -> dict | None:
    try:
        prompt = _render_template(template, test_case.input_vars)
    except KeyError as exc:
        _insert_result(run_id, test_case.id, None, {}, None, False, str(exc))
        progress.push(run_id, {"type": "case_error", "test_case_id": test_case.id, "error": str(exc)})
        return None

    params_json = json.dumps(params, sort_keys=True)
    key = cache.make_key(template, json.dumps(test_case.input_vars, sort_keys=True), model, params_json)

    cached_response = cache.get(key)
    start = time.monotonic()

    try:
        if cached_response is not None:
            raw_output = cached_response
            was_cached = True
        else:
            raw_output = await _complete_with_retry(provider, prompt, {**params, "model": model})
            cache.set(key, raw_output)
            was_cached = False
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        error_message = str(exc)
        _insert_result(run_id, test_case.id, None, {}, latency_ms, False, error_message)
        progress.push(run_id, {"type": "case_error", "test_case_id": test_case.id, "error": error_message})
        log.error("eval case failed", run_id=run_id, test_case_id=test_case.id, error=error_message)
        return None

    latency_ms = int((time.monotonic() - start) * 1000)

    metrics = await run_metrics(raw_output, test_case.expected_output, enabled_metrics, metric_ctx)
    _insert_result(run_id, test_case.id, raw_output, metrics, latency_ms, was_cached, None)
    progress.push(
        run_id,
        {
            "type": "case_complete",
            "test_case_id": test_case.id,
            "metrics": metrics,
            "latency_ms": latency_ms,
            "cached": was_cached,
        },
    )
    return {"metrics": metrics, "latency_ms": latency_ms}


def _summarize(case_results: list[dict | None], total_cases: int) -> dict:
    successes = [r for r in case_results if r is not None]
    error_count = total_cases - len(successes)

    metric_totals: dict[str, list[float]] = {}
    for result in successes:
        for name, score in result["metrics"].items():
            metric_totals.setdefault(name, []).append(score)

    avg_metrics = {name: sum(scores) / len(scores) for name, scores in metric_totals.items()}
    total_latency_ms = sum(r["latency_ms"] for r in successes)

    return {
        "avg_metrics": avg_metrics,
        "error_count": error_count,
        "total_latency_ms": total_latency_ms,
    }


async def run_evaluation(
    run_id: int,
    prompt_version: PromptVersion,
    test_cases: list[TestCase],
    provider_name: str,
    model: str,
    params: dict,
    enabled_metrics: list[str],
) -> None:
    _set_run_status(run_id, "running")
    progress.push(run_id, {"type": "run_started", "total_cases": len(test_cases)})

    provider = get_provider(provider_name)
    semaphore = asyncio.Semaphore(_CONCURRENCY.get(provider_name, 1))
    metric_ctx: dict = {}

    async def run_with_limit(test_case: TestCase) -> dict | None:
        async with semaphore:
            return await _run_case(
                run_id,
                test_case,
                prompt_version.template,
                provider,
                provider_name,
                model,
                params,
                enabled_metrics,
                metric_ctx,
            )

    case_results = await asyncio.gather(*(run_with_limit(tc) for tc in test_cases))

    summary = _summarize(case_results, len(test_cases))
    _set_run_status(run_id, "completed")
    progress.push(run_id, {"type": "run_completed", "summary": summary})
    log.info("eval run completed", run_id=run_id, **summary)


def enqueue_run(
    prompt_version_id: int,
    dataset_id: int,
    prompt_version: PromptVersion,
    test_cases: list[TestCase],
    provider_name: str,
    model: str,
    params: dict,
    enabled_metrics: list[str],
) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO runs (prompt_version_id, dataset_id, provider, model, params_json, status) "
            "VALUES (?, ?, ?, ?, ?, 'pending')",
            (prompt_version_id, dataset_id, provider_name, model, json.dumps(params)),
        )
        run_id = cursor.lastrowid
        assert run_id is not None

    asyncio.create_task(
        run_evaluation(run_id, prompt_version, test_cases, provider_name, model, params, enabled_metrics)
    )
    return run_id
