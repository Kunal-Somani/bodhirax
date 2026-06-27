from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

_model: "SentenceTransformer | None" = None


def _get_model() -> "SentenceTransformer":
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embedding(raw_output: str, expected_output: str | None, context: dict) -> float:
    if expected_output is None:
        return 0.0

    model = _get_model()
    vectors = model.encode([raw_output, expected_output])
    a, b = vectors[0], vectors[1]

    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0

    similarity = float(np.dot(a, b) / denom)
    return max(0.0, min(1.0, similarity))
