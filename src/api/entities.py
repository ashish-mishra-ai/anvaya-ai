"""Entity Knowledge Graph API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from src.auth import get_current_user

logger = logging.getLogger("anvaya.api.entities")

router = APIRouter(prefix="/api/v1", tags=["entities"])


class EntityResponse(BaseModel):
    id: str
    name: str
    type: str
    mention_count: int = 0
    first_seen: str = ""
    last_seen: str = ""


class EntityDetailResponse(EntityResponse):
    mentions: list[dict] = []
    related_entities: list[dict] = []


class EntityListResponse(BaseModel):
    entities: list[EntityResponse]
    total: int


@router.get("/entities", response_model=EntityListResponse)
async def list_entities(
    type: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    _user: str | None = Depends(get_current_user),
) -> EntityListResponse:
    """List all entities, optionally filtered by type."""
    from src.ai.entities import list_entities as _list

    entities = await _list(entity_type=type, limit=limit)
    return EntityListResponse(
        entities=[EntityResponse(**e) for e in entities],
        total=len(entities),
    )


@router.get("/entities/search")
async def search_entities(
    q: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    _user: str | None = Depends(get_current_user),
) -> list[EntityResponse]:
    """Search entities by name."""
    from src.ai.entities import entity_search

    results = await entity_search(q, limit=limit)
    return [EntityResponse(**r) for r in results]


@router.get("/entities/{entity_id}", response_model=EntityDetailResponse)
async def get_entity(
    entity_id: str,
    _user: str | None = Depends(get_current_user),
) -> EntityDetailResponse:
    """Get entity with all mentions and related entities."""
    from src.ai.entities import get_entity as _get

    entity = await _get(entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return EntityDetailResponse(**entity)


@router.post("/entities/extract/{note_id}")
async def extract_note_entities(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Manually trigger entity extraction for a note."""
    from src.ai.entities import extract_entities

    entities = await extract_entities(note_id)
    return {"note_id": note_id, "entities_extracted": len(entities), "entities": entities}


@router.get("/entities/graph/data")
async def entity_graph(
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Get entity co-occurrence graph for visualization.

    Returns nodes (entities) and edges (co-mentioned in same notes).
    """
    from src.database import get_db

    db = await get_db()

    # Get all entities
    entity_rows = await db.execute_fetchall(
        "SELECT id, name, type, mention_count FROM entities ORDER BY mention_count DESC"
    )

    # Get co-occurrence edges
    edge_rows = await db.execute_fetchall(
        """SELECT e1.id as source, e2.id as target,
                  e1.name as source_name, e2.name as target_name,
                  COUNT(*) as weight
           FROM entity_mentions em1
           JOIN entity_mentions em2 ON em1.note_id = em2.note_id
           JOIN entities e1 ON e1.id = em1.entity_id
           JOIN entities e2 ON e2.id = em2.entity_id
           WHERE em1.entity_id < em2.entity_id
           GROUP BY e1.id, e2.id
           ORDER BY weight DESC
           LIMIT 100"""
    )

    return {
        "nodes": [dict(r) for r in entity_rows],
        "edges": [dict(r) for r in edge_rows],
    }
