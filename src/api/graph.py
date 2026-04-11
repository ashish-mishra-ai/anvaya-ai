"""Graph API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import GraphEdge, GraphNode, GraphResponse

logger = logging.getLogger("anvaya.api.graph")

router = APIRouter(prefix="/api/v1", tags=["graph"])


async def fetch_graph_data(
    folder_id: str | None = None,
    type: str | None = None,
    min_strength: float = 0.0,
) -> GraphResponse:
    """Shared graph builder for API and MCP."""
    db = await get_db()

    conditions = ["n.deleted_at IS NULL"]
    params: list = []
    if folder_id:
        conditions.append("n.folder_id = ?")
        params.append(folder_id)
    if type:
        conditions.append("n.type = ?")
        params.append(type)
    where = " AND ".join(conditions)

    note_rows = await db.execute_fetchall(f"SELECT n.id, n.title, n.type FROM notes n WHERE {where}", params)
    note_ids = {r["id"] for r in note_rows}

    conn_counts: dict[str, int] = {}
    count_rows = await db.execute_fetchall(
        """SELECT note_id, COUNT(*) as cnt FROM (
               SELECT source_note_id as note_id FROM connections
               UNION ALL
               SELECT target_note_id as note_id FROM connections
           ) GROUP BY note_id"""
    )
    for r in count_rows:
        conn_counts[r["note_id"]] = r["cnt"]

    tag_rows = await db.execute_fetchall(
        """SELECT nt.note_id, t.name
           FROM note_tags nt JOIN tags t ON nt.tag_id = t.id"""
    )
    note_tags: dict[str, list[str]] = {}
    for r in tag_rows:
        note_tags.setdefault(r["note_id"], []).append(r["name"])

    nodes = [
        GraphNode(
            id=r["id"],
            title=r["title"],
            type=r["type"],
            connections=conn_counts.get(r["id"], 0),
            tags=note_tags.get(r["id"], []),
        )
        for r in note_rows
    ]

    edge_conditions = ["c.strength >= ?"]
    edge_params: list = [min_strength]

    edge_rows = await db.execute_fetchall(
        f"""SELECT c.source_note_id, c.target_note_id, c.strength, c.type,
                   c.explanation,
                   n1.title as source_title, n2.title as target_title
            FROM connections c
            JOIN notes n1 ON n1.id = c.source_note_id
            JOIN notes n2 ON n2.id = c.target_note_id
            WHERE {" AND ".join(edge_conditions)}
            ORDER BY c.strength DESC""",
        edge_params,
    )

    edges = [
        GraphEdge(
            source=r["source_note_id"],
            target=r["target_note_id"],
            source_title=r["source_title"] or "",
            target_title=r["target_title"] or "",
            strength=r["strength"],
            type=r["type"],
            connection_type=r["type"] or "",
            explanation=r["explanation"] or "",
        )
        for r in edge_rows
        if r["source_note_id"] in note_ids and r["target_note_id"] in note_ids
    ]

    return GraphResponse(nodes=nodes, edges=edges)


@router.get("/graph", response_model=GraphResponse)
async def get_graph(
    folder_id: str | None = None,
    type: str | None = None,
    min_strength: float = Query(0.0, ge=0.0, le=1.0),
    _user: str | None = Depends(get_current_user),
) -> GraphResponse:
    """Get all nodes (notes) and edges (connections) for graph visualization."""
    return await fetch_graph_data(folder_id=folder_id, type=type, min_strength=min_strength)
