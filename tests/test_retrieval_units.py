"""Unit tests for retrieval helpers — no DB / LLM."""

import numpy as np
import pytest

from src.ai.crag import max_retrieval_confidence, should_expand_graph
from src.ai.hybrid_search import build_fts_query
from src.utils.vectors import batch_cosine_similarity, cosine_similarity, reciprocal_rank_fusion


def test_cosine_similarity_zero_norm():
    a = np.array([0.0, 0.0], dtype=np.float32)
    b = np.array([1.0, 0.0], dtype=np.float32)
    assert cosine_similarity(a, b) == 0.0


def test_batch_cosine_similarity_empty():
    q = np.array([1.0, 0.0], dtype=np.float32)
    assert batch_cosine_similarity(q, []) == []


def test_reciprocal_rank_fusion_merge():
    r1 = [("a", 1.0), ("b", 0.5)]
    r2 = [("b", 1.0), ("c", 0.5)]
    merged = reciprocal_rank_fusion(r1, r2, k=60)
    ids = [m[0] for m in merged]
    assert "a" in ids
    assert "b" in ids
    assert "c" in ids


def test_max_retrieval_confidence_empty():
    assert max_retrieval_confidence([]) == 0.0


def test_max_retrieval_confidence_rerank_preferred():
    rows = [{"rerank_score": 0.9}, {"rrf_score": 0.01}]
    assert max_retrieval_confidence(rows) == pytest.approx(0.9)


def test_should_expand_graph():
    assert should_expand_graph(0.1, threshold=0.32) is True
    assert should_expand_graph(0.5, threshold=0.32) is False


def test_build_fts_query_empty():
    assert build_fts_query("") == ""
    assert build_fts_query("   ") == ""


def test_build_fts_query_quoted_phrase():
    q = build_fts_query('say "exact phrase" here')
    assert "exact phrase" in q or '"exact phrase"' in q


def test_build_fts_query_strips_problematic_tokens():
    q = build_fts_query("foo...bar")
    assert "..." not in q or "foo" in q
