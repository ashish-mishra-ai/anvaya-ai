"""Corrective RAG — retrieval confidence gating and graph expansion."""

from __future__ import annotations

import logging

logger = logging.getLogger("anvaya.crag")

# Below this, trigger extra graph hop / flag low confidence
DEFAULT_CONFIDENCE_THRESHOLD = 0.32


def max_retrieval_confidence(
    ordered_rows: list[dict],
) -> float:
    """Derive a 0–1 confidence from hybrid search rows."""
    if not ordered_rows:
        return 0.0
    best = 0.0
    for r in ordered_rows:
        rr = r.get("rerank_score")
        best = (
            max(best, float(rr))
            if rr is not None
            else max(best, min(1.0, float(r.get("rrf_score") or 0.0) * 25.0))
        )
    return min(1.0, best)


def should_expand_graph(confidence: float, threshold: float = DEFAULT_CONFIDENCE_THRESHOLD) -> bool:
    return confidence < threshold
