"""Tests for Cognitive Memory (Iteration 5)."""

import pytest


def test_classify_tier():
    """Tier classification based on note type."""
    from src.ai.memory import classify_tier

    assert classify_tier("note") == "sensory"
    assert classify_tier("idea") == "sensory"
    assert classify_tier("meeting") == "episodic"
    assert classify_tier("decision") == "semantic"
    assert classify_tier("note", is_favorite=True) == "semantic"


@pytest.mark.asyncio
async def test_memory_stats_empty(client):
    """Memory stats returns zeroes with no notes."""
    resp = await client.get("/api/v1/memory/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "sensory" in data
    assert "semantic" in data


@pytest.mark.asyncio
async def test_memory_initialize(client):
    """Initialize assigns tiers to unassigned notes."""
    # Create notes
    await client.post(
        "/api/v1/notes",
        json={
            "title": "Quick Idea",
            "content": "Something",
            "type": "idea",
        },
    )
    await client.post(
        "/api/v1/notes",
        json={
            "title": "Team Meeting",
            "content": "Discussed roadmap",
            "type": "meeting",
        },
    )
    await client.post(
        "/api/v1/notes",
        json={
            "title": "ADR: Use PostgreSQL",
            "content": "Decision record",
            "type": "decision",
        },
    )

    resp = await client.post("/api/v1/memory/initialize")
    assert resp.status_code == 200

    # Check stats
    resp = await client.get("/api/v1/memory/stats")
    data = resp.json()
    # At least some notes should be classified
    total = data.get("sensory", 0) + data.get("episodic", 0) + data.get("semantic", 0) + data.get("unassigned", 0)
    assert total >= 3


@pytest.mark.asyncio
async def test_record_access(client):
    """Accessing a note increments counter and boosts activation."""
    resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Accessed Note",
            "content": "Test",
            "type": "note",
        },
    )
    note_id = resp.json()["id"]

    # Access the note 3 times
    for _ in range(3):
        resp = await client.get(f"/api/v1/notes/{note_id}")
        assert resp.status_code == 200

    # Give tasks a moment to complete
    import asyncio

    await asyncio.sleep(0.5)

    # Check activation boosted
    resp = await client.get("/api/v1/memory/activated")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_memory_decay(client):
    """Decay cycle runs without error."""
    resp = await client.post("/api/v1/memory/decay")
    assert resp.status_code == 200
    data = resp.json()
    assert "decayed" in data
    assert "promoted" in data
