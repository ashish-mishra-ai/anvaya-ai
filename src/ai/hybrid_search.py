"""Hybrid BM25 (FTS5) + dense (sqlite-vec / numpy) + RRF + FlashRank re-ranking."""

from __future__ import annotations

import logging
import re
from typing import Any

from src.database import get_db
from src.utils.vectors import batch_cosine_similarity, blob_to_vector, reciprocal_rank_fusion

logger = logging.getLogger("anvaya.hybrid_search")

# Candidate pool before re-ranking
_RRF_POOL = 80
_RERANK_CANDIDATES = 40
_RERANK_TOP = 5


def build_fts_query(raw: str) -> str:
    """Build an FTS5 MATCH string: OR-join terms; boost exact tokens (error codes, quoted phrases)."""
    raw = raw.strip()
    if not raw:
        return ""

    phrases: list[str] = []
    for m in re.finditer(r'"([^"]+)"', raw):
        phrases.append(m.group(1).strip())
    stripped = re.sub(r'"[^"]+"', " ", raw)
    tokens: list[str] = []
    for p in phrases:
        if p:
            safe = p.replace('"', '""')
            tokens.append(f'"{safe}"')
    # FTS5 token characters are limited — avoid bare '.' and other punctuation in OR clauses
    stripped_alnum = re.sub(r"[^\w\s\-]", " ", stripped)
    for word in re.split(r"\s+", stripped_alnum):
        word = word.strip()
        if not word:
            continue
        if len(word) > 1:
            tokens.append(word)

    if not tokens:
        return ""
    # OR — any term matches (BM25 ranks exact / rare higher)
    seen: set[str] = set()
    uniq: list[str] = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return " OR ".join(uniq[:24])


async def lexical_search_notes(query: str, limit: int = 40) -> list[tuple[str, float, list[str]]]:
    """FTS5 BM25 over notes. Returns (note_id, score_higher_is_better, highlight_snippets)."""
    fts_query = build_fts_query(query)
    if not fts_query:
        return []

    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT n.id, bm25(notes_fts) AS score,
                  snippet(notes_fts, 0, '<mark>', '</mark>', '...', 32) AS title_snip,
                  snippet(notes_fts, 1, '<mark>', '</mark>', '...', 64) AS content_snip
           FROM notes_fts
           JOIN notes n ON notes_fts.rowid = n.rowid
           WHERE notes_fts MATCH ? AND n.deleted_at IS NULL
           ORDER BY bm25(notes_fts)
           LIMIT ?""",
        (fts_query, limit),
    )
    results: list[tuple[str, float, list[str]]] = []
    for r in rows:
        highlights: list[str] = []
        if r["title_snip"]:
            highlights.append(r["title_snip"])
        if r["content_snip"]:
            highlights.append(r["content_snip"])
        # bm25 returns negative values (lower is better) — invert for fusion ranking
        results.append((r["id"], -float(r["score"]), highlights))
    return results


async def dense_search_notes(query: str, limit: int = 40) -> list[tuple[str, float]]:
    """Semantic search: sqlite-vec KNN when available, else numpy cosine over embeddings."""
    try:
        from src.ai.embeddings import generate_embeddings
        from src.ai.sqlite_vec_store import knn_search_note_ids

        query_embeddings = await generate_embeddings([query])
        query_vec = query_embeddings[0]
    except Exception as e:
        logger.warning("Dense search — embedding error: %s", e)
        return []

    knn = await knn_search_note_ids(query_vec, k=limit)
    if knn:
        # Convert L2 distance to a higher-is-better score for display / fusion ranks
        return [(nid, 1.0 / (1.0 + dist)) for nid, dist in knn]

    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT e.note_id, e.vector
           FROM embeddings e
           JOIN notes n ON e.note_id = n.id
           WHERE n.deleted_at IS NULL""",
    )
    if not rows:
        return []

    note_ids = [r["note_id"] for r in rows]
    vectors = [blob_to_vector(r["vector"]) for r in rows]
    similarities = batch_cosine_similarity(query_vec, vectors)

    best: dict[str, float] = {}
    for nid, sim in zip(note_ids, similarities, strict=False):
        if nid not in best or sim > best[nid]:
            best[nid] = sim

    ranked = sorted(best.items(), key=lambda x: x[1], reverse=True)
    return ranked[:limit]


async def hybrid_search_pipeline(
    query: str,
    *,
    limit: int = 20,
    rerank: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    """RRF fusion of lexical + dense, optional FlashRank on top candidates.

    Returns (ordered_results, highlights_by_note_id).
    Each result dict: note_id, score (rerank or fused), rrf_score, rerank_score | None
    """
    kw_results = await lexical_search_notes(query, limit=_RRF_POOL)
    sem_results = await dense_search_notes(query, limit=_RRF_POOL)

    highlights_map: dict[str, list[str]] = {nid: hl for nid, _, hl in kw_results}

    kw_ranked = [(nid, score) for nid, score, _ in kw_results]
    fused = reciprocal_rank_fusion(kw_ranked, sem_results, k=60)
    fused = fused[:_RERANK_CANDIDATES]

    rrf_by_id = {nid: score for nid, score in fused}

    if rerank and fused:
        from src.ai.reranker import rerank_passages

        db = await get_db()
        passages: list[tuple[str, str]] = []
        for nid, _ in fused[:_RERANK_CANDIDATES]:
            rows = await db.execute_fetchall(
                "SELECT title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
                (nid,),
            )
            if rows:
                title = rows[0]["title"] or ""
                body = (rows[0]["content"] or "")[:2000]
                passages.append((nid, f"{title}\n{body}"))

        top_rr = rerank_passages(query, passages, top_n=_RERANK_TOP)
        rerank_order = [nid for nid, _ in top_rr]
        rerank_scores = {nid: sc for nid, sc in top_rr}
        rest = [nid for nid, _ in fused if nid not in set(rerank_order)]
        final_ids = rerank_order + rest

        results = []
        for nid in final_ids[:limit]:
            rrf_val = float(rrf_by_id.get(nid, 0.0))
            rr = rerank_scores.get(nid)
            display_score = float(rr) if rr is not None else rrf_val
            results.append(
                {
                    "note_id": nid,
                    "score": display_score,
                    "rrf_score": rrf_val,
                    "rerank_score": float(rr) if rr is not None else None,
                },
            )
        return results, highlights_map

    results = []
    for nid, rrf_val in fused[:limit]:
        rv = float(rrf_val)
        results.append(
            {
                "note_id": nid,
                "score": rv,
                "rrf_score": rv,
                "rerank_score": None,
            },
        )
    return results, highlights_map
