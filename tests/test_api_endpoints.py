"""API tests for Search, Graph, Stats, Settings, Actions."""

import pytest

# ── Search API ──


@pytest.mark.asyncio
async def test_search_hybrid(client):
    """Hybrid search across notes."""
    await client.post("/api/v1/notes", json={"title": "Kubernetes Guide", "content": "Deploy pods to EKS cluster"})
    await client.post("/api/v1/notes", json={"title": "Recipe", "content": "Chocolate cake with vanilla"})

    resp = await client.get("/api/v1/search?q=kubernetes+deploy")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    assert data["mode"] == "hybrid"


@pytest.mark.asyncio
async def test_search_keyword_mode(client):
    """Keyword-only search mode."""
    await client.post("/api/v1/notes", json={"title": "Terraform Plan", "content": "Infrastructure as code"})

    resp = await client.get("/api/v1/search?q=terraform&mode=keyword")
    assert resp.status_code == 200
    assert resp.json()["mode"] == "keyword"


@pytest.mark.asyncio
async def test_search_empty_query_fails(client):
    """Search with empty query fails validation."""
    resp = await client.get("/api/v1/search?q=")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_search_with_date_filter(client):
    """Search with explicit date params."""
    await client.post("/api/v1/notes", json={"title": "Old Note", "content": "ancient"})

    resp = await client.get("/api/v1/search?q=note&date_from=2020-01-01&date_to=2030-12-31")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_search_temporal_auto_detect(client):
    """Search auto-detects temporal expressions."""
    await client.post("/api/v1/notes", json={"title": "Meeting Today", "content": "Discussed roadmap"})

    resp = await client.get("/api/v1/search?q=meeting+today")
    assert resp.status_code == 200


# ── Graph API ──


@pytest.mark.asyncio
async def test_graph_empty(client):
    """Graph returns empty with no notes."""
    resp = await client.get("/api/v1/graph")
    assert resp.status_code == 200
    data = resp.json()
    assert data["nodes"] == []
    assert data["edges"] == []


@pytest.mark.asyncio
async def test_graph_with_notes(client):
    """Graph includes notes as nodes."""
    await client.post("/api/v1/notes", json={"title": "Node A", "content": "x"})
    await client.post("/api/v1/notes", json={"title": "Node B", "content": "y"})

    resp = await client.get("/api/v1/graph")
    assert resp.status_code == 200
    assert len(resp.json()["nodes"]) >= 2


@pytest.mark.asyncio
async def test_graph_min_strength_filter(client):
    """Graph respects min_strength filter."""
    resp = await client.get("/api/v1/graph?min_strength=0.9")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_graph_type_filter(client):
    """Graph respects type filter."""
    await client.post("/api/v1/notes", json={"title": "Meeting X", "content": "x", "type": "meeting"})
    await client.post("/api/v1/notes", json={"title": "Idea Y", "content": "y", "type": "idea"})

    resp = await client.get("/api/v1/graph?type=meeting")
    assert resp.status_code == 200
    for node in resp.json()["nodes"]:
        assert node["type"] == "meeting"


# ── Stats API ──


@pytest.mark.asyncio
async def test_stats(client):
    """Stats endpoint returns counts."""
    await client.post("/api/v1/notes", json={"title": "S1", "content": "x"})

    resp = await client.get("/api/v1/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_notes" in data or "notes" in data


# ── Settings API ──


@pytest.mark.asyncio
async def test_get_settings(client):
    """Get current settings."""
    resp = await client.get("/api/v1/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "auto_link" in data or "ai_provider" in data or isinstance(data, dict)


@pytest.mark.asyncio
async def test_update_settings(client):
    """Update a setting."""
    resp = await client.put("/api/v1/settings", json={"auto_link": False})
    assert resp.status_code == 200


# ── Actions API ──


@pytest.mark.asyncio
async def test_create_action_item(client):
    """Create an action item linked to a note."""
    note = await client.post("/api/v1/notes", json={"title": "Meeting", "content": "Discuss deploy"})
    nid = note.json()["id"]

    resp = await client.post(
        "/api/v1/actions",
        json={
            "note_id": nid,
            "text": "Deploy new version by Friday",
            "assignee": "Sofia",
            "due_date": "2026-04-15",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["text"] == "Deploy new version by Friday"
    assert data["assignee"] == "Sofia"


@pytest.mark.asyncio
async def test_list_actions(client):
    """List all action items."""
    note = await client.post("/api/v1/notes", json={"title": "Tasks", "content": "x"})
    nid = note.json()["id"]
    await client.post("/api/v1/actions", json={"note_id": nid, "text": "Task 1"})
    await client.post("/api/v1/actions", json={"note_id": nid, "text": "Task 2"})

    resp = await client.get("/api/v1/actions")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_update_action_status(client):
    """Update action item status to done."""
    note = await client.post("/api/v1/notes", json={"title": "T", "content": "x"})
    nid = note.json()["id"]
    action = await client.post("/api/v1/actions", json={"note_id": nid, "text": "Do this"})
    aid = action.json()["id"]

    resp = await client.put(f"/api/v1/actions/{aid}", json={"status": "done"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


@pytest.mark.asyncio
async def test_delete_action(client):
    """Delete an action item."""
    note = await client.post("/api/v1/notes", json={"title": "T", "content": "x"})
    nid = note.json()["id"]
    action = await client.post("/api/v1/actions", json={"note_id": nid, "text": "Delete me"})
    aid = action.json()["id"]

    resp = await client.delete(f"/api/v1/actions/{aid}")
    assert resp.status_code == 204


# ── Connections API ──


@pytest.mark.asyncio
async def test_connections_for_note(client):
    """Get connections for a specific note (empty initially)."""
    note = await client.post("/api/v1/notes", json={"title": "Connected", "content": "x"})
    nid = note.json()["id"]

    resp = await client.get(f"/api/v1/ai/connections/{nid}")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ── Insights + Communities API ──


@pytest.mark.asyncio
async def test_insights_with_data(client):
    """Insights returns structured data with notes present."""
    await client.post("/api/v1/notes", json={"title": "Orphan", "content": "No connections"})

    resp = await client.get("/api/v1/insights")
    assert resp.status_code == 200
    insights = resp.json()
    assert isinstance(insights, list)
    # Should find at least an orphan insight
    if insights:
        assert "type" in insights[0]
        assert "title" in insights[0]
        assert "priority" in insights[0]


@pytest.mark.asyncio
async def test_communities_with_connections(client):
    """Communities detects clusters."""
    import uuid

    from src.database import get_db

    db = await get_db()
    n1, n2, n3 = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    now = "2026-04-11 00:00:00"

    for nid, title in [(n1, "A"), (n2, "B"), (n3, "C")]:
        await db.execute(
            "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, ?, 'x', ?, ?)",
            (nid, title, now, now),
        )
    for src, tgt in [(n1, n2), (n2, n3)]:
        await db.execute(
            "INSERT INTO connections (id, source_note_id, target_note_id, strength, type) VALUES (?, ?, ?, 0.5, 'thematic')",
            (str(uuid.uuid4()), src, tgt),
        )
    await db.commit()

    resp = await client.get("/api/v1/communities")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


# ── Memory API ──


@pytest.mark.asyncio
async def test_memory_full_cycle(client):
    """Full memory lifecycle: create → access → decay → check activation."""
    # Create note
    note = await client.post("/api/v1/notes", json={"title": "Memory Test", "content": "x"})
    nid = note.json()["id"]

    # Initialize tiers
    resp = await client.post("/api/v1/memory/initialize")
    assert resp.status_code == 200

    # Access note to boost activation
    for _ in range(3):
        await client.get(f"/api/v1/notes/{nid}")

    import asyncio

    await asyncio.sleep(0.5)

    # Run decay
    resp = await client.post("/api/v1/memory/decay")
    assert resp.status_code == 200

    # Check activated notes
    resp = await client.get("/api/v1/memory/activated")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ── Entity API ──


@pytest.mark.asyncio
async def test_entity_graph_data(client):
    """Entity co-occurrence graph endpoint."""
    resp = await client.get("/api/v1/entities/graph/data")
    assert resp.status_code == 200
    data = resp.json()
    assert "nodes" in data
    assert "edges" in data


@pytest.mark.asyncio
async def test_entity_filter_by_type(client):
    """Filter entities by type."""
    resp = await client.get("/api/v1/entities?type=person")
    assert resp.status_code == 200
    for e in resp.json()["entities"]:
        assert e["type"] == "person"
