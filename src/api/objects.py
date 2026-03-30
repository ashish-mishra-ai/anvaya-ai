"""Objects CRUD API — typed knowledge objects (generalizes notes)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import (
    ObjectCreate,
    ObjectListResponse,
    ObjectResponse,
    ObjectUpdate,
    TagResponse,
)

router = APIRouter(prefix="/api/v1", tags=["objects"])


# --- Helpers ---


async def _get_object_tags(object_id: str) -> list[TagResponse]:
    """Fetch tags for an object."""
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT t.id, t.name, t.color, t.is_auto, ot.confidence, ot.source
           FROM tags t JOIN object_tags ot ON t.id = ot.tag_id
           WHERE ot.object_id = ?""",
        (object_id,),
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


async def _get_connections_count(object_id: str) -> int:
    """Count connections for an object (checks both notes-based and object-based connections)."""
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT COUNT(*) as cnt FROM connections
           WHERE source_note_id = ? OR target_note_id = ?""",
        (object_id, object_id),
    )
    return rows[0]["cnt"] if rows else 0


async def _object_row_to_response(row: dict, include_tags: bool = True) -> ObjectResponse:
    """Convert a database row to ObjectResponse."""
    tags = await _get_object_tags(row["id"]) if include_tags else []
    connections_count = await _get_connections_count(row["id"])

    metadata = row["metadata"] if row["metadata"] else "{}"
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except (json.JSONDecodeError, TypeError):
            metadata = {}

    return ObjectResponse(
        id=row["id"],
        type=row["type"],
        title=row["title"],
        content=row["content"] or "",
        metadata=metadata,
        space_id=row["space_id"],
        is_favorite=bool(row["is_favorite"]),
        freshness=row["freshness"] if row["freshness"] is not None else 1.0,
        freshness_updated=row["freshness_updated"],
        triage_status=row["triage_status"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        deleted_at=row["deleted_at"],
        tags=tags,
        connections_count=connections_count,
    )


async def _sync_object_tags(object_id: str, tag_names: list[str]) -> None:
    """Sync tags for an object — create missing tags, link/unlink."""
    db = await get_db()
    await db.execute(
        "DELETE FROM object_tags WHERE object_id = ? AND source = 'manual'", (object_id,)
    )
    for name in tag_names:
        name = name.strip()
        if not name:
            continue
        row = await db.execute_fetchall(
            "SELECT id FROM tags WHERE name = ?", (name,)
        )
        if row:
            tag_id = row[0]["id"]
        else:
            tag_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO tags (id, name) VALUES (?, ?)", (tag_id, name)
            )
        await db.execute(
            "INSERT OR IGNORE INTO object_tags (object_id, tag_id, source) VALUES (?, ?, 'manual')",
            (object_id, tag_id),
        )
    await db.commit()


def _trigger_object_background_processing(
    background_tasks: BackgroundTasks, object_id: str
) -> None:
    """Fire background AI processing for an object (reuses note pipeline)."""
    from src.ai.tasks import process_note

    background_tasks.add_task(process_note, object_id)


# --- Objects CRUD ---


@router.post("/objects", response_model=ObjectResponse, status_code=201)
async def create_object(
    obj: ObjectCreate,
    background_tasks: BackgroundTasks,
    _user: str | None = Depends(get_current_user),
) -> ObjectResponse:
    """Create a new typed object."""
    db = await get_db()
    object_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    metadata_json = json.dumps(obj.metadata) if obj.metadata else "{}"

    await db.execute(
        """INSERT INTO objects (id, type, title, content, metadata, space_id, is_favorite,
               freshness, freshness_updated, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 1.0, ?, ?, ?)""",
        (
            object_id, obj.type.value, obj.title, obj.content,
            metadata_json, obj.space_id, int(obj.is_favorite), now, now, now,
        ),
    )

    # Also insert into notes table for backward compatibility
    await db.execute(
        """INSERT INTO notes (id, type, title, content, folder_id, is_favorite, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            object_id, obj.type.value, obj.title, obj.content,
            obj.space_id, int(obj.is_favorite), now, now,
        ),
    )
    await db.commit()

    if obj.tags:
        await _sync_object_tags(object_id, obj.tags)
        # Also sync to note_tags for backward compat
        for name in obj.tags:
            name = name.strip()
            if not name:
                continue
            row = await db.execute_fetchall("SELECT id FROM tags WHERE name = ?", (name,))
            if row:
                tag_id = row[0]["id"]
                await db.execute(
                    "INSERT OR IGNORE INTO note_tags (note_id, tag_id, source) VALUES (?, ?, 'manual')",
                    (object_id, tag_id),
                )
        await db.commit()

    # Trigger background AI processing
    _trigger_object_background_processing(background_tasks, object_id)

    row = await db.execute_fetchall("SELECT * FROM objects WHERE id = ?", (object_id,))
    return await _object_row_to_response(row[0])


@router.get("/objects", response_model=ObjectListResponse)
async def list_objects(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    type: str | None = None,
    space_id: str | None = None,
    tag: str | None = None,
    favorite: bool | None = None,
    triage_status: str | None = None,
    freshness_min: float | None = None,
    sort: str = Query("updated_at"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    _user: str | None = Depends(get_current_user),
) -> ObjectListResponse:
    """List objects with pagination and filtering."""
    sort_map = {"recent": "updated_at", "oldest": "created_at", "alpha": "title"}
    sort = sort_map.get(sort, sort)
    if sort not in ("created_at", "updated_at", "title", "freshness"):
        sort = "updated_at"

    db = await get_db()
    conditions = ["o.deleted_at IS NULL"]
    params: list = []

    if type:
        conditions.append("o.type = ?")
        params.append(type)
    if space_id:
        conditions.append("o.space_id = ?")
        params.append(space_id)
    if favorite is not None:
        conditions.append("o.is_favorite = ?")
        params.append(int(favorite))
    if triage_status:
        conditions.append("o.triage_status = ?")
        params.append(triage_status)
    if freshness_min is not None:
        conditions.append("o.freshness >= ?")
        params.append(freshness_min)
    if tag:
        conditions.append(
            "o.id IN (SELECT ot.object_id FROM object_tags ot JOIN tags t ON ot.tag_id = t.id WHERE t.name = ?)"
        )
        params.append(tag)

    where = " AND ".join(conditions)

    count_row = await db.execute_fetchall(
        f"SELECT COUNT(*) as cnt FROM objects o WHERE {where}", params
    )
    total = count_row[0]["cnt"]

    offset = (page - 1) * per_page
    rows = await db.execute_fetchall(
        f"""SELECT * FROM objects o WHERE {where}
            ORDER BY o.{sort} {order}
            LIMIT ? OFFSET ?""",
        params + [per_page, offset],
    )

    objects = [await _object_row_to_response(r) for r in rows]
    return ObjectListResponse(objects=objects, total=total, page=page, per_page=per_page)


@router.get("/objects/{object_id}", response_model=ObjectResponse)
async def get_object(
    object_id: str,
    _user: str | None = Depends(get_current_user),
) -> ObjectResponse:
    """Get a single object by ID."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT * FROM objects WHERE id = ? AND deleted_at IS NULL", (object_id,)
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Object not found")
    return await _object_row_to_response(rows[0])


@router.put("/objects/{object_id}", response_model=ObjectResponse)
async def update_object(
    object_id: str,
    update: ObjectUpdate,
    background_tasks: BackgroundTasks,
    _user: str | None = Depends(get_current_user),
) -> ObjectResponse:
    """Update an existing object."""
    db = await get_db()
    existing = await db.execute_fetchall(
        "SELECT * FROM objects WHERE id = ? AND deleted_at IS NULL", (object_id,)
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Object not found")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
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
    if update.metadata is not None:
        fields.append("metadata = ?")
        params.append(json.dumps(update.metadata))
    if update.space_id is not None:
        fields.append("space_id = ?")
        params.append(update.space_id)
    if update.is_favorite is not None:
        fields.append("is_favorite = ?")
        params.append(int(update.is_favorite))

    # Reset freshness on content update
    if update.content is not None or update.title is not None:
        fields.append("freshness = 1.0")
        fields.append("freshness_updated = ?")
        params.append(now)

    fields.append("updated_at = ?")
    params.append(now)
    params.append(object_id)

    await db.execute(
        f"UPDATE objects SET {', '.join(fields)} WHERE id = ?", params
    )

    # Also update notes table for backward compat
    note_fields = []
    note_params: list = []
    if update.title is not None:
        note_fields.append("title = ?")
        note_params.append(update.title)
    if update.content is not None:
        note_fields.append("content = ?")
        note_params.append(update.content)
    if update.type is not None:
        note_fields.append("type = ?")
        note_params.append(update.type.value)
    if update.space_id is not None:
        note_fields.append("folder_id = ?")
        note_params.append(update.space_id)
    if update.is_favorite is not None:
        note_fields.append("is_favorite = ?")
        note_params.append(int(update.is_favorite))
    if note_fields:
        note_fields.append("updated_at = ?")
        note_params.append(now)
        note_params.append(object_id)
        await db.execute(
            f"UPDATE notes SET {', '.join(note_fields)} WHERE id = ?", note_params
        )

    await db.commit()

    if update.tags is not None:
        await _sync_object_tags(object_id, update.tags)

    if update.title is not None or update.content is not None:
        _trigger_object_background_processing(background_tasks, object_id)

    row = await db.execute_fetchall("SELECT * FROM objects WHERE id = ?", (object_id,))
    return await _object_row_to_response(row[0])


@router.delete("/objects/{object_id}", status_code=204)
async def delete_object(
    object_id: str,
    _user: str | None = Depends(get_current_user),
) -> None:
    """Soft delete an object."""
    db = await get_db()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    result = await db.execute(
        "UPDATE objects SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL",
        (now, object_id),
    )
    # Also soft delete from notes for backward compat
    await db.execute(
        "UPDATE notes SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL",
        (now, object_id),
    )
    await db.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Object not found")


@router.post("/objects/{object_id}/favorite", response_model=ObjectResponse)
async def toggle_object_favorite(
    object_id: str,
    _user: str | None = Depends(get_current_user),
) -> ObjectResponse:
    """Toggle favorite status for an object."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT * FROM objects WHERE id = ? AND deleted_at IS NULL", (object_id,)
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Object not found")

    new_fav = 0 if rows[0]["is_favorite"] else 1
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "UPDATE objects SET is_favorite = ?, updated_at = ? WHERE id = ?",
        (new_fav, now, object_id),
    )
    # Sync to notes table
    await db.execute(
        "UPDATE notes SET is_favorite = ?, updated_at = ? WHERE id = ?",
        (new_fav, now, object_id),
    )
    await db.commit()

    row = await db.execute_fetchall("SELECT * FROM objects WHERE id = ?", (object_id,))
    return await _object_row_to_response(row[0])
