"""Tests for Communities + Proactive Insights (Iteration 4)."""

import pytest


@pytest.mark.asyncio
async def test_communities_empty(client):
    """Communities returns empty with no notes."""
    resp = await client.get("/api/v1/communities")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_insights_empty(client):
    """Insights returns empty list with no data."""
    resp = await client.get("/api/v1/insights")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_community_detection_with_connections(client):
    """Communities detects clusters from connected notes."""
    import uuid

    from src.database import get_db

    db = await get_db()
    now = "2026-04-11 00:00:00"

    # Create 4 notes
    note_ids = []
    for title in ["Note A", "Note B", "Note C", "Note D"]:
        nid = str(uuid.uuid4())
        await db.execute(
            "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (nid, title, f"Content of {title}", now, now),
        )
        note_ids.append(nid)
    await db.commit()

    # Create connections: A-B, B-C (cluster 1), D is isolated
    for src, tgt, strength in [(note_ids[0], note_ids[1], 0.5), (note_ids[1], note_ids[2], 0.4)]:
        await db.execute(
            "INSERT INTO connections (id, source_note_id, target_note_id, strength, type) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), src, tgt, strength, "thematic"),
        )
    await db.commit()

    from src.ai.communities import detect_communities

    communities = await detect_communities(min_strength=0.3)

    # Should find 1 community with A, B, C (not D)
    assert len(communities) >= 1
    first = communities[0]
    assert first["note_count"] >= 2
    community_note_ids = [n["id"] for n in first["notes"]]
    assert note_ids[3] not in community_note_ids  # D should be excluded


@pytest.mark.asyncio
async def test_insights_orphan_detection(client):
    """Insights detects orphan notes (no connections)."""
    import uuid

    from src.database import get_db

    db = await get_db()
    now = "2026-04-11 00:00:00"

    # Create an isolated note
    nid = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (nid, "Lonely Note", "This note has no friends", now, now),
    )
    await db.commit()

    from src.ai.proactive import generate_insights

    insights = await generate_insights()

    orphan_insights = [i for i in insights if i["type"] == "orphan_note"]
    assert len(orphan_insights) >= 1
    assert any("Lonely Note" in i["title"] for i in orphan_insights)
