"""Smoke tests for MCP server tool callables."""

import json

import pytest


@pytest.mark.asyncio
async def test_search_graph_uses_pipeline(monkeypatch):
    from src.mcp_server import server

    async def fake_pipeline(query: str, limit: int = 40, rerank: bool = True):
        return ([{"note": {"title": "T", "id": "1"}}], None)

    monkeypatch.setattr("src.ai.hybrid_search.hybrid_search_pipeline", fake_pipeline)
    out = await server.search_graph("hello", 10)
    data = json.loads(out)
    assert data[0]["note"]["title"] == "T"


@pytest.mark.asyncio
async def test_get_note_by_id_found(client):
    from src.mcp_server import server

    r = await client.post(
        "/api/v1/notes",
        json={"title": "MCP Note", "content": "body", "type": "note"},
    )
    assert r.status_code in (200, 201)
    nid = r.json()["id"]

    out = await server.get_note_by_id(nid)
    data = json.loads(out)
    assert data["title"] == "MCP Note"
    assert data["content"] == "body"


@pytest.mark.asyncio
async def test_get_note_by_id_missing(client):
    from src.mcp_server import server

    out = await server.get_note_by_id("00000000-0000-0000-0000-000000000000")
    assert json.loads(out) == {"error": "not_found"}


@pytest.mark.asyncio
async def test_get_related_nodes_serializes_graph(monkeypatch):
    from src.ai.graph_rag import GraphContext
    from src.mcp_server import server

    async def fake_expand(*_a, **_kw):
        return [
            GraphContext(
                note_id="n1",
                title="T",
                content="c",
                hop=1,
                connection_type="ref",
                connection_strength=0.5,
            )
        ]

    monkeypatch.setattr("src.ai.graph_rag.graph_expand", fake_expand)
    out = await server.get_related_nodes("seed-id", max_notes=5)
    data = json.loads(out)
    assert len(data) == 1
    assert data[0]["note_id"] == "n1"
    assert data[0]["connection_type"] == "ref"
