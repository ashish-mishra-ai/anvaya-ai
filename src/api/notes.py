"""Notes CRUD API endpoints."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime

logger = logging.getLogger("anvaya.api.notes")

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import (
    FolderCreate,
    FolderResponse,
    NoteCreate,
    NoteListResponse,
    NoteResponse,
    NoteUpdate,
    TagCreate,
    TagResponse,
)

router = APIRouter(prefix="/api/v1", tags=["notes"])


# --- Helpers ---


async def _get_note_tags(note_id: str) -> list[TagResponse]:
    """Fetch tags for a note."""
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT t.id, t.name, t.color, t.is_auto, nt.confidence, nt.source
           FROM tags t JOIN note_tags nt ON t.id = nt.tag_id
           WHERE nt.note_id = ?""",
        (note_id,),
    )
    return [
        TagResponse(
            id=r["id"],
            name=r["name"],
            color=r["color"],
            is_auto=bool(r["is_auto"]),
            confidence=r["confidence"],
            source=r["source"],
        )
        for r in rows
    ]


async def _note_row_to_response(row: dict, include_tags: bool = True) -> NoteResponse:
    """Convert a database row to NoteResponse."""
    tags = await _get_note_tags(row["id"]) if include_tags else []
    return NoteResponse(
        id=row["id"],
        type=row["type"],
        title=row["title"],
        content=row["content"],
        folder_id=row["folder_id"],
        is_favorite=bool(row["is_favorite"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        deleted_at=row["deleted_at"],
        tags=tags,
    )


async def _sync_note_tags(note_id: str, tag_names: list[str]) -> None:
    """Sync tags for a note — create missing tags, link/unlink."""
    db = await get_db()
    # Remove existing manual tags
    await db.execute("DELETE FROM note_tags WHERE note_id = ? AND source = 'manual'", (note_id,))
    for name in tag_names:
        name = name.strip()
        if not name:
            continue
        # Get or create tag
        row = await db.execute_fetchall("SELECT id FROM tags WHERE name = ?", (name,))
        if row:
            tag_id = row[0]["id"]
        else:
            tag_id = str(uuid.uuid4())
            await db.execute("INSERT INTO tags (id, name) VALUES (?, ?)", (tag_id, name))
        await db.execute(
            "INSERT OR IGNORE INTO note_tags (note_id, tag_id, source) VALUES (?, ?, 'manual')",
            (note_id, tag_id),
        )
    await db.commit()


def _trigger_background_processing(background_tasks: BackgroundTasks, note_id: str) -> None:
    """Fire background AI processing for a note."""
    from src.ai.tasks import process_note

    background_tasks.add_task(process_note, note_id)


# --- Notes CRUD ---


@router.post("/notes", response_model=NoteResponse, status_code=201)
async def create_note(
    note: NoteCreate,
    background_tasks: BackgroundTasks,
    _user: str | None = Depends(get_current_user),
) -> NoteResponse:
    """Create a new note."""
    db = await get_db()
    note_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """INSERT INTO notes (id, type, title, content, folder_id, is_favorite, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            note_id,
            note.type.value,
            note.title,
            note.content,
            note.folder_id,
            int(note.is_favorite),
            now,
            now,
        ),
    )
    await db.commit()

    # Sync tags
    if note.tags:
        await _sync_note_tags(note_id, note.tags)

    # Trigger background AI processing
    _trigger_background_processing(background_tasks, note_id)

    row = await db.execute_fetchall("SELECT * FROM notes WHERE id = ?", (note_id,))
    return await _note_row_to_response(row[0])


@router.get("/notes", response_model=NoteListResponse)
async def list_notes(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    type: str | None = None,
    folder_id: str | None = None,
    tag: str | None = None,
    favorite: bool | None = None,
    sort: str = Query("updated_at"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    _user: str | None = Depends(get_current_user),
) -> NoteListResponse:
    """List notes with pagination and filtering."""
    # Map frontend sort names to DB columns
    sort_map = {"recent": "updated_at", "oldest": "created_at", "alpha": "title"}
    sort = sort_map.get(sort, sort)
    if sort not in ("created_at", "updated_at", "title"):
        sort = "updated_at"
    db = await get_db()
    conditions = ["n.deleted_at IS NULL"]
    params: list = []

    if type:
        conditions.append("n.type = ?")
        params.append(type)
    if folder_id:
        conditions.append("n.folder_id = ?")
        params.append(folder_id)
    if favorite is not None:
        conditions.append("n.is_favorite = ?")
        params.append(int(favorite))
    if tag:
        conditions.append(
            "n.id IN (SELECT nt.note_id FROM note_tags nt JOIN tags t ON nt.tag_id = t.id WHERE t.name = ?)"
        )
        params.append(tag)

    where = " AND ".join(conditions)

    # Count
    count_row = await db.execute_fetchall(f"SELECT COUNT(*) as cnt FROM notes n WHERE {where}", params)
    total = count_row[0]["cnt"]

    # Fetch
    offset = (page - 1) * per_page
    rows = await db.execute_fetchall(
        f"""SELECT * FROM notes n WHERE {where}
            ORDER BY n.{sort} {order}
            LIMIT ? OFFSET ?""",
        params + [per_page, offset],
    )

    notes = [await _note_row_to_response(r) for r in rows]
    return NoteListResponse(notes=notes, total=total, page=page, per_page=per_page)


@router.get("/notes/{note_id}", response_model=NoteResponse)
async def get_note(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> NoteResponse:
    """Get a single note by ID."""
    db = await get_db()
    rows = await db.execute_fetchall("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Note not found")

    # Record access for spreading activation
    try:
        from src.ai.memory import record_access

        asyncio.create_task(record_access(note_id))
    except Exception as e:
        logger.debug("record_access failed (non-critical): %s", e)

    return await _note_row_to_response(rows[0])


@router.put("/notes/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: str,
    update: NoteUpdate,
    background_tasks: BackgroundTasks,
    _user: str | None = Depends(get_current_user),
) -> NoteResponse:
    """Update an existing note."""
    db = await get_db()
    existing = await db.execute_fetchall("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Note not found")

    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    fields = []
    params: list = []
    if update.title is not None:
        fields.append("title = ?")
        params.append(update.title)
    if update.content is not None:
        fields.append("content = ?")
        params.append(update.content)
    if update.type is not None:
        fields.append("type = ?")
        params.append(update.type.value)
    if update.folder_id is not None:
        fields.append("folder_id = ?")
        params.append(update.folder_id)
    if update.is_favorite is not None:
        fields.append("is_favorite = ?")
        params.append(int(update.is_favorite))

    fields.append("updated_at = ?")
    params.append(now)
    params.append(note_id)

    await db.execute(f"UPDATE notes SET {', '.join(fields)} WHERE id = ?", params)
    await db.commit()

    # Sync tags
    if update.tags is not None:
        await _sync_note_tags(note_id, update.tags)

    # Re-trigger background processing if content changed
    if update.title is not None or update.content is not None:
        _trigger_background_processing(background_tasks, note_id)

    row = await db.execute_fetchall("SELECT * FROM notes WHERE id = ?", (note_id,))
    return await _note_row_to_response(row[0])


@router.delete("/notes/{note_id}", status_code=204)
async def delete_note(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> None:
    """Soft delete a note."""
    db = await get_db()
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    result = await db.execute(
        "UPDATE notes SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL",
        (now, note_id),
    )
    await db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Note not found")


@router.post("/notes/{note_id}/favorite", response_model=NoteResponse)
async def toggle_favorite(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> NoteResponse:
    """Toggle favorite status for a note."""
    db = await get_db()
    rows = await db.execute_fetchall("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Note not found")
    new_fav = 0 if rows[0]["is_favorite"] else 1
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "UPDATE notes SET is_favorite = ?, updated_at = ? WHERE id = ?",
        (new_fav, now, note_id),
    )
    await db.commit()
    row = await db.execute_fetchall("SELECT * FROM notes WHERE id = ?", (note_id,))
    return await _note_row_to_response(row[0])


# --- Folders CRUD ---


@router.post("/folders", response_model=FolderResponse, status_code=201)
async def create_folder(
    folder: FolderCreate,
    _user: str | None = Depends(get_current_user),
) -> FolderResponse:
    """Create a new folder."""
    db = await get_db()
    folder_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "INSERT INTO folders (id, name, parent_id, icon, color, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (folder_id, folder.name, folder.parent_id, folder.icon, folder.color, now),
    )
    await db.commit()
    return FolderResponse(
        id=folder_id,
        name=folder.name,
        parent_id=folder.parent_id,
        icon=folder.icon,
        color=folder.color,
        created_at=now,
    )


@router.get("/folders", response_model=list[FolderResponse])
async def list_folders(
    _user: str | None = Depends(get_current_user),
) -> list[FolderResponse]:
    """List all folders."""
    db = await get_db()
    rows = await db.execute_fetchall("SELECT * FROM folders ORDER BY name")
    return [
        FolderResponse(
            id=r["id"],
            name=r["name"],
            parent_id=r["parent_id"],
            icon=r["icon"],
            color=r["color"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.put("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: str,
    folder: FolderCreate,
    _user: str | None = Depends(get_current_user),
) -> FolderResponse:
    """Update a folder."""
    db = await get_db()
    result = await db.execute(
        "UPDATE folders SET name = ?, parent_id = ?, icon = ?, color = ? WHERE id = ?",
        (folder.name, folder.parent_id, folder.icon, folder.color, folder_id),
    )
    await db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Folder not found")
    rows = await db.execute_fetchall("SELECT * FROM folders WHERE id = ?", (folder_id,))
    r = rows[0]
    return FolderResponse(
        id=r["id"],
        name=r["name"],
        parent_id=r["parent_id"],
        icon=r["icon"],
        color=r["color"],
        created_at=r["created_at"],
    )


@router.delete("/folders/{folder_id}", status_code=204)
async def delete_folder(
    folder_id: str,
    _user: str | None = Depends(get_current_user),
) -> None:
    """Delete a folder. Notes in this folder have their folder_id cleared."""
    db = await get_db()
    await db.execute("UPDATE notes SET folder_id = NULL WHERE folder_id = ?", (folder_id,))
    result = await db.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
    await db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Folder not found")


# --- Tags CRUD ---


@router.post("/tags", response_model=TagResponse, status_code=201)
async def create_tag(
    tag: TagCreate,
    _user: str | None = Depends(get_current_user),
) -> TagResponse:
    """Create a new tag."""
    db = await get_db()
    # Check uniqueness
    existing = await db.execute_fetchall("SELECT id FROM tags WHERE name = ?", (tag.name,))
    if existing:
        raise HTTPException(status_code=409, detail="Tag already exists")
    tag_id = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO tags (id, name, color) VALUES (?, ?, ?)",
        (tag_id, tag.name, tag.color),
    )
    await db.commit()
    return TagResponse(id=tag_id, name=tag.name, color=tag.color, is_auto=False)


@router.get("/tags", response_model=list[TagResponse])
async def list_tags(
    _user: str | None = Depends(get_current_user),
) -> list[TagResponse]:
    """List all tags."""
    db = await get_db()
    rows = await db.execute_fetchall("SELECT * FROM tags ORDER BY name")
    return [TagResponse(id=r["id"], name=r["name"], color=r["color"], is_auto=bool(r["is_auto"])) for r in rows]


@router.delete("/tags/{tag_id}", status_code=204)
async def delete_tag(
    tag_id: str,
    _user: str | None = Depends(get_current_user),
) -> None:
    """Delete a tag and unlink from all notes."""
    db = await get_db()
    await db.execute("DELETE FROM note_tags WHERE tag_id = ?", (tag_id,))
    result = await db.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
    await db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Tag not found")
