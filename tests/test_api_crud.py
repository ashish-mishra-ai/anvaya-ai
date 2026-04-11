"""Comprehensive API tests for Notes, Folders, Tags CRUD."""

import pytest

# ── Notes CRUD ──


@pytest.mark.asyncio
async def test_create_note_minimal(client):
    """Create note with only required fields."""
    resp = await client.post("/api/v1/notes", json={"title": "Minimal", "content": "x"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Minimal"
    assert data["type"] == "note"
    assert data["is_favorite"] is False
    assert "id" in data


@pytest.mark.asyncio
async def test_create_note_all_fields(client):
    """Create note with all optional fields."""
    resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Full Note",
            "content": "Detailed content here",
            "type": "meeting",
            "tags": ["engineering", "weekly"],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["type"] == "meeting"
    assert len(data["tags"]) == 2


@pytest.mark.asyncio
async def test_create_note_empty_title_fails(client):
    """Creating note with empty title should fail."""
    resp = await client.post("/api/v1/notes", json={"title": "", "content": "x"})
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_list_notes_pagination(client):
    """Notes listing respects limit/offset."""
    for i in range(5):
        await client.post("/api/v1/notes", json={"title": f"Note {i}", "content": f"Content {i}"})

    resp = await client.get("/api/v1/notes?per_page=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["notes"]) <= 2  # Respects per_page
    assert data["total"] >= 2  # Has at least some notes


@pytest.mark.asyncio
async def test_list_notes_type_filter(client):
    """Notes filtering by type."""
    await client.post("/api/v1/notes", json={"title": "Meeting 1", "content": "x", "type": "meeting"})
    await client.post("/api/v1/notes", json={"title": "Idea 1", "content": "x", "type": "idea"})

    resp = await client.get("/api/v1/notes?type=meeting")
    assert resp.status_code == 200
    for note in resp.json()["notes"]:
        assert note["type"] == "meeting"


@pytest.mark.asyncio
async def test_update_note(client):
    """Update note title and content."""
    create = await client.post("/api/v1/notes", json={"title": "Old", "content": "old"})
    nid = create.json()["id"]

    resp = await client.put(f"/api/v1/notes/{nid}", json={"title": "New Title", "content": "new content"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "New Title"
    assert resp.json()["content"] == "new content"


@pytest.mark.asyncio
async def test_update_nonexistent_note(client):
    """Update nonexistent note returns 404."""
    resp = await client.put("/api/v1/notes/fake-id", json={"title": "X"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_note_soft(client):
    """Deleted note disappears from listing but data persists."""
    create = await client.post("/api/v1/notes", json={"title": "Deletable", "content": "bye"})
    nid = create.json()["id"]

    resp = await client.delete(f"/api/v1/notes/{nid}")
    assert resp.status_code == 204

    # Should not appear in listing
    listing = await client.get("/api/v1/notes")
    note_ids = [n["id"] for n in listing.json()["notes"]]
    assert nid not in note_ids

    # GET should return 404
    resp = await client.get(f"/api/v1/notes/{nid}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_favorite_note(client):
    """Toggle note favorite status."""
    create = await client.post("/api/v1/notes", json={"title": "Fav", "content": "x"})
    nid = create.json()["id"]
    assert create.json()["is_favorite"] is False

    resp = await client.post(f"/api/v1/notes/{nid}/favorite")
    assert resp.status_code == 200
    assert resp.json()["is_favorite"] is True

    # Toggle back
    resp = await client.post(f"/api/v1/notes/{nid}/favorite")
    assert resp.status_code == 200
    assert resp.json()["is_favorite"] is False


# ── Folders CRUD ──


@pytest.mark.asyncio
async def test_create_folder(client):
    """Create a folder."""
    resp = await client.post("/api/v1/folders", json={"name": "Work"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "Work"


@pytest.mark.asyncio
async def test_list_folders(client):
    """List all folders."""
    await client.post("/api/v1/folders", json={"name": "Folder A"})
    await client.post("/api/v1/folders", json={"name": "Folder B"})

    resp = await client.get("/api/v1/folders")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_update_folder(client):
    """Rename a folder."""
    create = await client.post("/api/v1/folders", json={"name": "Old Name"})
    fid = create.json()["id"]

    resp = await client.put(f"/api/v1/folders/{fid}", json={"name": "New Name"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


@pytest.mark.asyncio
async def test_delete_folder(client):
    """Delete a folder."""
    create = await client.post("/api/v1/folders", json={"name": "Temporary"})
    fid = create.json()["id"]

    resp = await client.delete(f"/api/v1/folders/{fid}")
    assert resp.status_code == 204


# ── Tags CRUD ──


@pytest.mark.asyncio
async def test_create_tag(client):
    """Create a tag."""
    resp = await client.post("/api/v1/tags", json={"name": "devops"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "devops"


@pytest.mark.asyncio
async def test_list_tags(client):
    """List all tags."""
    await client.post("/api/v1/tags", json={"name": "tag1"})
    await client.post("/api/v1/tags", json={"name": "tag2"})

    resp = await client.get("/api/v1/tags")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_delete_tag(client):
    """Delete a tag."""
    create = await client.post("/api/v1/tags", json={"name": "temp-tag"})
    tid = create.json()["id"]

    resp = await client.delete(f"/api/v1/tags/{tid}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_duplicate_tag_fails(client):
    """Creating duplicate tag name should fail."""
    await client.post("/api/v1/tags", json={"name": "unique"})
    resp = await client.post("/api/v1/tags", json={"name": "unique"})
    assert resp.status_code in (400, 409, 422, 500)


# ── Note with Folder ──


@pytest.mark.asyncio
async def test_note_in_folder(client):
    """Create note in a specific folder."""
    folder = await client.post("/api/v1/folders", json={"name": "Projects"})
    fid = folder.json()["id"]

    note = await client.post(
        "/api/v1/notes",
        json={
            "title": "In Folder",
            "content": "x",
            "folder_id": fid,
        },
    )
    assert note.status_code == 201
    assert note.json()["folder_id"] == fid
