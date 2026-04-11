"""Anvaya MCP — tools and resources for Claude Desktop / SSE clients."""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger("anvaya.mcp")


@asynccontextmanager
async def _lifespan(_app: Any):
    from src.database import close_db, get_db

    await get_db()
    yield {}
    await close_db()


mcp = FastMCP(
    "anvaya",
    instructions=(
        "Search and extend the user's Anvaya knowledge graph (notes, connections, entities). "
        "Use search_graph for hybrid retrieval, get_note_by_id for full text, "
        "get_related_nodes for graph neighbours, create_insight to save synthesized notes."
    ),
    lifespan=_lifespan,
)


@mcp.tool(name="search_graph", description="Hybrid search (keywords + semantic) over notes.")
async def search_graph(query: str, limit: int = 15) -> str:
    from src.ai.hybrid_search import hybrid_search_pipeline

    rows, _ = await hybrid_search_pipeline(query, limit=min(limit, 50), rerank=True)
    return json.dumps(rows, indent=2)


@mcp.tool(name="get_note_by_id", description="Fetch a single note by id (title, content, metadata).")
async def get_note_by_id(note_id: str) -> str:
    from src.database import get_db

    db = await get_db()
    rows = list(
        await db.execute_fetchall(
            "SELECT id, type, title, content, created_at, updated_at FROM notes WHERE id = ? AND deleted_at IS NULL",
            (note_id,),
        )
    )
    if not rows:
        return json.dumps({"error": "not_found"})
    return json.dumps(dict(rows[0]), indent=2)


@mcp.tool(name="create_insight", description="Create a new insight / synthesis note linked to the graph.")
async def create_insight(title: str, content: str, note_type: str = "idea") -> str:
    import uuid
    from datetime import UTC, datetime

    from src.database import get_db

    note_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    db = await get_db()
    await db.execute(
        """INSERT INTO notes (id, type, title, content, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (note_id, note_type, title, content, now, now),
    )
    await db.commit()
    try:
        from src.ai.tasks import process_note

        await process_note(note_id)
    except Exception as e:
        logger.warning("post-process insight failed: %s", e)
    return json.dumps({"note_id": note_id, "title": title})


@mcp.tool(name="get_related_nodes", description="Notes connected to a note in the knowledge graph (1–2 hops).")
async def get_related_nodes(note_id: str, max_notes: int = 12) -> str:
    from src.ai.graph_rag import graph_expand

    ctx = await graph_expand([note_id], max_hops=2, min_strength=0.2, max_total=max_notes)
    out = [
        {
            "note_id": c.note_id,
            "title": c.title,
            "hop": c.hop,
            "connection_type": c.connection_type,
            "strength": c.connection_strength,
        }
        for c in ctx
    ]
    return json.dumps(out, indent=2)


@mcp.resource("anvaya://graph/viz")
async def graph_viz_resource() -> str:
    """Dynamic JSON graph suitable for visualization clients."""
    from src.api.graph import fetch_graph_data

    g = await fetch_graph_data()
    return g.model_dump_json(indent=2)


def run_stdio() -> None:
    mcp.run(transport="stdio")


def run_sse(host: str | None = None, port: int | None = None) -> None:
    if host:
        os.environ["FASTMCP_HOST"] = host
    if port:
        os.environ["FASTMCP_PORT"] = str(port)
    mcp.run(transport="sse")
