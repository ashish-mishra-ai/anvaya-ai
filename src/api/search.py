"""Search API endpoints — keyword, semantic, and hybrid search."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import NoteResponse, SearchMode, SearchResponse, SearchResult, TagResponse
from src.utils.vectors import batch_cosine_similarity, blob_to_vector, reciprocal_rank_fusion

logger = logging.getLogger("anvaya.search")

router = APIRouter(prefix="/api/v1", tags=["search"])


async def _note_to_response(row: dict) -> NoteResponse:
    """Convert note row to NoteResponse with tags."""
    db = await get_db()
    tag_rows = await db.execute_fetchall(
        """SELECT t.id, t.name, t.color, t.is_auto, nt.confidence, nt.source
           FROM tags t JOIN note_tags nt ON t.id = nt.tag_id
           WHERE nt.note_id = ?""",
        (row["id"],),
    )
    tags = [
        TagResponse(
            id=t["id"],
            name=t["name"],
            color=t["color"],
            is_auto=bool(t["is_auto"]),
            confidence=t["confidence"],
            source=t["source"],
        )
        for t in tag_rows
    ]
    return NoteResponse(
        id=row["id"],
        type=row["type"],
        title=row["title"],
        content=row["content"],
        folder_id=row["folder_id"],
        is_favorite=bool(row["is_favorite"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        deleted_at=row["deleted_at"],
        tags=tags,
    )


async def keyword_search(query: str, limit: int = 20) -> list[tuple[str, float, list[str]]]:
    """Run FTS5 keyword search. Returns list of (note_id, bm25_score, highlight_snippets)."""
    import re

    # Sanitize for FTS5 — strip special chars that cause syntax errors
    sanitized = re.sub(r"[^\w\s]", " ", query).strip()
    words = [w for w in sanitized.split() if len(w) > 1]
    if not words:
        return []
    fts_query = " OR ".join(words[:10])

    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT n.id, bm25(notes_fts) as score,
                  snippet(notes_fts, 0, '<mark>', '</mark>', '...', 32) as title_snip,
                  snippet(notes_fts, 1, '<mark>', '</mark>', '...', 64) as content_snip
           FROM notes_fts
           JOIN notes n ON notes_fts.rowid = n.rowid
           WHERE notes_fts MATCH ? AND n.deleted_at IS NULL
           ORDER BY bm25(notes_fts)
           LIMIT ?""",
        (fts_query, limit),
    )
    results = []
    for r in rows:
        highlights = []
        if r["title_snip"]:
            highlights.append(r["title_snip"])
        if r["content_snip"]:
            highlights.append(r["content_snip"])
        # BM25 returns negative values (lower = better), normalize to positive
        results.append((r["id"], -float(r["score"]), highlights))
    return results


async def semantic_search(query: str, limit: int = 20) -> list[tuple[str, float]]:
    """Run semantic search using embeddings. Returns list of (note_id, similarity_score)."""
    try:
        from src.ai.embeddings import generate_embeddings

        query_embeddings = await generate_embeddings([query])
        query_vec = query_embeddings[0]
    except Exception as e:
        logger.warning("Semantic search failed — embedding error: %s", e)
        return []

    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT e.note_id, e.vector
           FROM embeddings e
           JOIN notes n ON e.note_id = n.id
           WHERE n.deleted_at IS NULL"""
    )

    if not rows:
        return []

    note_ids = [r["note_id"] for r in rows]
    vectors = [blob_to_vector(r["vector"]) for r in rows]
    similarities = batch_cosine_similarity(query_vec, vectors)

    # Deduplicate by note_id (keep highest score per note)
    best: dict[str, float] = {}
    for nid, sim in zip(note_ids, similarities, strict=False):
        if nid not in best or sim > best[nid]:
            best[nid] = sim

    ranked = sorted(best.items(), key=lambda x: x[1], reverse=True)
    return ranked[:limit]


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    mode: SearchMode = Query(SearchMode.hybrid, description="Search mode"),
    limit: int = Query(20, ge=1, le=100),
    date_from: str | None = Query(None, description="Filter: notes created on or after (YYYY-MM-DD)"),
    date_to: str | None = Query(None, description="Filter: notes created on or before (YYYY-MM-DD)"),
    _user: str | None = Depends(get_current_user),
) -> SearchResponse:
    """Search notes using keyword, semantic, or hybrid mode with optional date filter."""

    # Auto-detect temporal expressions if no explicit date params
    if not date_from and not date_to:
        try:
            from src.ai.temporal import parse_temporal_expression, strip_temporal_from_query

            date_from, date_to = parse_temporal_expression(q)
            if date_from or date_to:
                q = strip_temporal_from_query(q) or q  # Keep original if stripping empties it
        except Exception:
            pass
    results: list[SearchResult] = []
    highlights_map: dict[str, list[str]] = {}

    if mode == SearchMode.keyword:
        kw_results = await keyword_search(q, limit)
        note_ids = [nid for nid, _, _ in kw_results]
        scores = {nid: score for nid, score, _ in kw_results}
        highlights_map = {nid: hl for nid, _, hl in kw_results}

    elif mode == SearchMode.semantic:
        sem_results = await semantic_search(q, limit)
        note_ids = [nid for nid, _ in sem_results]
        scores = {nid: score for nid, score in sem_results}

    else:  # hybrid
        kw_results = await keyword_search(q, limit * 2)
        sem_results = await semantic_search(q, limit * 2)

        highlights_map = {nid: hl for nid, _, hl in kw_results}

        kw_ranked = [(nid, score) for nid, score, _ in kw_results]
        fused = reciprocal_rank_fusion(kw_ranked, sem_results)
        fused = fused[:limit]
        note_ids = [nid for nid, _ in fused]
        scores = {nid: score for nid, score in fused}

    # Fetch full note data (with optional date filter)
    db = await get_db()
    for nid in note_ids:
        rows = await db.execute_fetchall("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (nid,))
        if rows:
            # Apply date filter
            if date_from or date_to:
                created = rows[0]["created_at"][:10]
                if date_from and created < date_from:
                    continue
                if date_to and created > date_to:
                    continue
            note_resp = await _note_to_response(rows[0])
            results.append(
                SearchResult(
                    note=note_resp,
                    score=scores.get(nid, 0.0),
                    highlights=highlights_map.get(nid, []),
                )
            )

    return SearchResponse(
        results=results,
        total=len(results),
        mode=mode.value,
        query=q,
    )
