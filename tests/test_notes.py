"""Tests for notes CRUD endpoints."""

import pytest


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.3.2"


@pytest.mark.asyncio
async def test_create_note(client):
    resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Test Note",
            "content": "Hello world",
            "type": "note",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Test Note"
    assert data["content"] == "Hello world"
    assert data["type"] == "note"
    assert "id" in data
    return data["id"]


@pytest.mark.asyncio
async def test_get_note(client):
    # Create first
    create_resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Get Me",
            "content": "Find this note",
        },
    )
    note_id = create_resp.json()["id"]

    # Get it
    resp = await client.get(f"/api/v1/notes/{note_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == note_id
    assert data["title"] == "Get Me"


@pytest.mark.asyncio
async def test_list_notes(client):
    # Create a couple
    await client.post("/api/v1/notes", json={"title": "Note 1", "content": "A"})
    await client.post("/api/v1/notes", json={"title": "Note 2", "content": "B"})

    resp = await client.get("/api/v1/notes")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 2
    assert len(data["notes"]) >= 2


@pytest.mark.asyncio
async def test_update_note(client):
    create_resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Original",
            "content": "Before",
        },
    )
    note_id = create_resp.json()["id"]

    resp = await client.put(
        f"/api/v1/notes/{note_id}",
        json={
            "title": "Updated",
            "content": "After",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Updated"
    assert data["content"] == "After"


@pytest.mark.asyncio
async def test_delete_note(client):
    create_resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Delete Me",
            "content": "Goodbye",
        },
    )
    note_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/notes/{note_id}")
    assert resp.status_code == 204

    # Should not appear in list
    list_resp = await client.get("/api/v1/notes")
    ids = [n["id"] for n in list_resp.json()["notes"]]
    assert note_id not in ids


@pytest.mark.asyncio
async def test_get_nonexistent_note(client):
    resp = await client.get("/api/v1/notes/nonexistent-id")
    assert resp.status_code == 404
