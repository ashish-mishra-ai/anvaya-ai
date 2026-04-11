"""Cross-encoder re-ranking via FlashRank (ONNX, local)."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger("anvaya.reranker")


@lru_cache(maxsize=1)
def _ranker():
    from flashrank import Ranker

    from src.config import get_config

    cfg = get_config()
    cache_dir = os.environ.get("ANVAYA_FLASHRANK_CACHE", str(Path(cfg.data.models_path) / "flashrank"))
    os.makedirs(cache_dir, exist_ok=True)
    model = os.environ.get("ANVAYA_RERANKER_MODEL", "ms-marco-MiniLM-L-12-v2")
    return Ranker(model_name=model, cache_dir=cache_dir, max_length=512)


def rerank_passages(query: str, passages: list[tuple[str, str]], top_n: int = 5) -> list[tuple[str, float]]:
    """Re-score (note_id, passage_text) pairs. Returns top_n by cross-encoder score."""
    if not passages:
        return []
    try:
        from flashrank import RerankRequest

        ranker = _ranker()
        req = RerankRequest(
            query=query,
            passages=[{"id": nid, "text": text[:4000]} for nid, text in passages],
        )
        ranked = ranker.rerank(req)
        out: list[tuple[str, float]] = []
        for p in ranked[:top_n]:
            pid = p.get("id")
            score = float(p.get("score", 0.0))
            if pid:
                out.append((str(pid), score))
        return out
    except Exception as e:
        logger.warning("FlashRank rerank failed: %s", e)
        return [(nid, 0.0) for nid, _ in passages[:top_n]]
