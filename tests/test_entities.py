"""Tests for Entity Knowledge Graph (Iteration 2)."""

import pytest


@pytest.mark.asyncio
async def test_entities_list_empty(client):
    """Entity list returns empty when no entities exist."""
    resp = await client.get("/api/v1/entities")
    assert resp.status_code == 200
    data = resp.json()
    assert data["entities"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_entity_search_empty(client):
    """Entity search returns empty for no matches."""
    resp = await client.get("/api/v1/entities/search?q=nonexistent")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_entity_not_found(client):
    """Get nonexistent entity returns 404."""
    resp = await client.get("/api/v1/entities/fake-id")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_heuristic_extraction(client):
    """Test heuristic entity extraction (no LLM needed)."""
    from src.ai.entities import _heuristic_extract

    entities = _heuristic_extract(
        "Sprint Retro Discussion",
        "Sofia mentioned Kubernetes deployment issues. The MTTR was too high. "
        "Alex Chen suggested using PostgreSQL for the audit log. "
        "Decision: switch to weekly on-call rotation.",
    )

    names = [e["name"].lower() for e in entities]
    types = [e["type"] for e in entities]

    # Should find people
    assert any("sofia" in n for n in names) or any("alex chen" in n for n in names)
    # Should find tech
    assert any("kubernetes" in n for n in names) or any("postgresql" in n for n in names)
    # Should find metrics
    assert any("mttr" in n for n in names)
    assert "technology" in types
    assert "metric" in types


@pytest.mark.asyncio
async def test_entity_graph_empty(client):
    """Entity graph returns empty structure when no entities."""
    resp = await client.get("/api/v1/entities/graph/data")
    assert resp.status_code == 200
    data = resp.json()
    assert data["nodes"] == []
    assert data["edges"] == []
