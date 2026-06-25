import re


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def exact(raw_output: str, expected_output: str | None, context: dict) -> float:
    if expected_output is None:
        return 0.0
    return 1.0 if _normalize(raw_output) == _normalize(expected_output) else 0.0
