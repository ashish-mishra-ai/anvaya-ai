"""Search API — hybrid FTS5 + sqlite-vec / dense + RRF + FlashRank re-ranking."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import NoteResponse, SearchMode, SearchResponse, SearchResult, TagResponse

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


# Backwards compatibility — graph RAG / chat import these names
async def keyword_search(query: str, limit: int = 20) -> list[tuple[str, float, list[str]]]:
    """FTS5 keyword search (BM25). Used by chat and legacy callers."""
    from src.ai.hybrid_search import lexical_search_notes

    return await lexical_search_notes(query, limit=limit)


async def semantic_search(query: str, limit: int = 20) -> list[tuple[str, float]]:
    """Dense vector search. Used by chat and legacy callers."""
    from src.ai.hybrid_search import dense_search_notes

    return await dense_search_notes(query, limit=limit)


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    mode: SearchMode = Query(SearchMode.hybrid, description="Search mode"),
    limit: int = Query(20, ge=1, le=100),
    date_from: str | None = Query(None, description="Filter: notes created on or after (YYYY-MM-DD)"),
    date_to: str | None = Query(None, description="Filter: notes created on or before (YYYY-MM-DD)"),
    _user: str | None = Depends(get_current_user),
) -> SearchResponse:
    """Search notes — hybrid mode uses BM25 + dense + RRF + optional FlashRank re-ranking."""

    if not date_from and not date_to:
        try:
            from src.ai.temporal import parse_temporal_expression, strip_temporal_from_query

            date_from, date_to = parse_temporal_expression(q)
            if date_from or date_to:
                q = strip_temporal_from_query(q) or q
        except Exception:
            pass

    from src.ai.hybrid_search import dense_search_notes, hybrid_search_pipeline, lexical_search_notes

    highlights_map: dict[str, list[str]] = {}
    ordered: list[dict] = []

    if mode == SearchMode.keyword:
        kw_results = await lexical_search_notes(q, limit=limit * 2)
        highlights_map = {nid: hl for nid, _, hl in kw_results}
        ordered = [
            {
                "note_id": nid,
                "score": float(score),
                "rrf_score": float(score),
                "rerank_score": None,
            }
            for nid, score, _ in kw_results[:limit]
        ]

    elif mode == SearchMode.semantic:
        sem = await dense_search_notes(q, limit=limit)
        ordered = [
            {
                "note_id": nid,
                "score": float(score),
                "rrf_score": float(score),
                "rerank_score": None,
            }
            for nid, score in sem
        ]

    else:
        ordered, highlights_map = await hybrid_search_pipeline(q, limit=limit, rerank=True)

    db = await get_db()
    results: list[SearchResult] = []
    for row in ordered:
        nid = row["note_id"]
        rows = await db.execute_fetchall("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (nid,))
        if not rows:
            continue
        if date_from or date_to:
            created = rows[0]["created_at"][:10]
            if date_from and created < date_from:
                continue
            if date_to and created > date_to:
                continue
        note_resp = await _note_to_response(rows[0])
        rr = row.get("rerank_score")
        rc = float(rr) if rr is not None else min(1.0, float(row.get("rrf_score") or 0.0) * 25.0)

        results.append(
            SearchResult(
                note=note_resp,
                score=float(row.get("score", 0.0)),
                highlights=highlights_map.get(nid, []),
                rrf_score=float(row["rrf_score"]) if row.get("rrf_score") is not None else None,
                rerank_score=float(row["rerank_score"]) if row.get("rerank_score") is not None else None,
                retrieval_confidence=rc,
            ),
        )

    return SearchResponse(
        results=results,
        total=len(results),
        mode=mode.value,
        query=q,
    )
