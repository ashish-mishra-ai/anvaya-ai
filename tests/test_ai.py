"""Tests for AI endpoints."""

import pytest


@pytest.mark.asyncio
async def test_connections_empty(client):
    # Create a note
    create_resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Lonely Note",
            "content": "No connections yet",
        },
    )
    note_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/ai/connections/{note_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_stats(client):
    resp = await client.get("/api/v1/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_notes" in data
    assert "total_connections" in data
    assert "streak_days" in data


@pytest.mark.asyncio
async def test_graph_empty(client):
    resp = await client.get("/api/v1/graph")
    assert resp.status_code == 200
    data = resp.json()
    assert "nodes" in data
    assert "edges" in data
