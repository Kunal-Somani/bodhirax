import re

_JUDGE_PROMPT = """You are evaluating an AI model's output against an expected answer.

Rubric: {rubric}

Expected output:
{expected_output}

Actual output:
{raw_output}

Score the actual output from 1 (poor) to 5 (excellent) against the rubric and expected output.
Respond with the score as a number, followed by a one-line justification.
"""


def _extract_score(response: str) -> int:
    match = re.search(r"[1-5]", response)
    if not match:
        raise ValueError(f"llm_judge: couldn't parse a 1-5 score from response: {response!r}")
    return int(match.group())


async def llm_judge(raw_output: str, expected_output: str | None, context: dict) -> float:
    provider = context.get("judge_provider")
    if provider is None:
        raise ValueError("llm_judge: context must include 'judge_provider'")

    rubric = context.get("rubric", "Does the actual output match the expected output in meaning?")
    model = context.get("judge_model")
    if not model:
        raise ValueError("llm_judge: context must include 'judge_model'")

    prompt = _JUDGE_PROMPT.format(
        rubric=rubric,
        expected_output=expected_output or "(none provided)",
        raw_output=raw_output,
    )

    response = await provider.complete(prompt, {"model": model})
    score = _extract_score(response)
    return (score - 1) / 4.0
