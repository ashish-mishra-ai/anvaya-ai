"""Anvaya MCP — tools and resources for Claude Desktop / SSE clients."""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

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


def _sse_bind_guard(bind_host: str, has_bearer: bool) -> None:
    """Refuse unauthenticated MCP SSE on all interfaces (high severity if exposed)."""
    public = bind_host in ("0.0.0.0", "::", "[::]")
    if public and not has_bearer and os.environ.get("ANVAYA_MCP_INSECURE_PUBLIC_BIND", "").strip() != "1":
        raise SystemExit(
            "MCP SSE: refusing to bind to all interfaces without ANVAYA_MCP_TOKEN. "
            "Set ANVAYA_MCP_TOKEN (clients use Authorization: Bearer <token>), use --host 127.0.0.1, "
            "or set ANVAYA_MCP_INSECURE_PUBLIC_BIND=1 only if you accept unauthenticated network access."
        )


def run_stdio() -> None:
    mcp.run(transport="stdio")


async def _serve_sse_async() -> None:
    import uvicorn

    app = mcp.sse_app()
    token = (os.environ.get("ANVAYA_MCP_TOKEN") or "").strip()
    if token:

        class _BearerAuth(BaseHTTPMiddleware):
            def __init__(self, app: Any, secret: str) -> None:
                super().__init__(app)
                self._secret = secret

            async def dispatch(self, request: Any, call_next: Any) -> Any:
                if request.headers.get("authorization") != f"Bearer {self._secret}":
                    return JSONResponse({"detail": "Unauthorized"}, status_code=401)
                return await call_next(request)

        app.add_middleware(_BearerAuth, secret=token)

    bind_host = os.environ.get("FASTMCP_HOST", "127.0.0.1")
    _sse_bind_guard(bind_host, bool(token))
    port = int(os.environ.get("FASTMCP_PORT", "8765"))
    log_level = os.environ.get("FASTMCP_LOG_LEVEL", "info").lower()
    config = uvicorn.Config(app, host=bind_host, port=port, log_level=log_level)
    await uvicorn.Server(config).serve()


def run_sse(host: str | None = None, port: int | None = None) -> None:
    import anyio

    if host is not None:
        os.environ["FASTMCP_HOST"] = host
    if port is not None:
        os.environ["FASTMCP_PORT"] = str(port)
    anyio.run(_serve_sse_async)
