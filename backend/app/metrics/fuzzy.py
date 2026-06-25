from rapidfuzz import fuzz


def fuzzy(raw_output: str, expected_output: str | None, context: dict) -> float:
    if expected_output is None:
        return 0.0
    return fuzz.ratio(raw_output, expected_output) / 100.0
