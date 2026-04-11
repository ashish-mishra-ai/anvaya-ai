"""Thinking Threads API — semantic version control for evolving ideas."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.objects import _object_row_to_response
from src.auth import get_current_user
from src.database import get_db
from src.models import (
    ObjectResponse,
    ThreadDetailResponse,
    ThreadEntryCreate,
    ThreadEntryResponse,
)

router = APIRouter(prefix="/api/v1", tags=["threads"])


async def _entry_row_to_response(row: dict) -> ThreadEntryResponse:
    return ThreadEntryResponse(
        id=row["id"],
        thread_id=row["thread_id"],
        content=row["content"],
        entry_type=row["entry_type"],
        linked_object_id=row["linked_object_id"],
        version_label=row["version_label"],
        created_at=row["created_at"],
    )


@router.get("/threads", response_model=list[ObjectResponse])
async def list_threads(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    _user: str | None = Depends(get_current_user),
) -> list[ObjectResponse]:
    """List all Thread objects."""
    db = await get_db()
    offset = (page - 1) * per_page
    rows = await db.execute_fetchall(
        """SELECT * FROM objects
           WHERE type = 'thread' AND deleted_at IS NULL
           ORDER BY updated_at DESC
           LIMIT ? OFFSET ?""",
        (per_page, offset),
    )
    return [await _object_row_to_response(r) for r in rows]


@router.get("/threads/{thread_id}", response_model=ThreadDetailResponse)
async def get_thread(
    thread_id: str,
    _user: str | None = Depends(get_current_user),
) -> ThreadDetailResponse:
    """Get a thread with all its entries."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT * FROM objects WHERE id = ? AND type = 'thread' AND deleted_at IS NULL",
        (thread_id,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Thread not found")

    obj = await _object_row_to_response(rows[0])

    entry_rows = await db.execute_fetchall(
        "SELECT * FROM thread_entries WHERE thread_id = ? ORDER BY created_at ASC",
        (thread_id,),
    )
    entries = [await _entry_row_to_response(r) for r in entry_rows]

    return ThreadDetailResponse(object=obj, entries=entries)


@router.post(
    "/threads/{thread_id}/entries",
    response_model=ThreadEntryResponse,
    status_code=201,
)
async def add_thread_entry(
    thread_id: str,
    entry: ThreadEntryCreate,
    _user: str | None = Depends(get_current_user),
) -> ThreadEntryResponse:
    """Add an entry to a thinking thread."""
    db = await get_db()

    # Verify thread exists
    rows = await db.execute_fetchall(
        "SELECT id FROM objects WHERE id = ? AND type = 'thread' AND deleted_at IS NULL",
        (thread_id,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Thread not found")

    entry_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """INSERT INTO thread_entries (id, thread_id, content, entry_type, linked_object_id, version_label, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            entry_id,
            thread_id,
            entry.content,
            entry.entry_type.value,
            entry.linked_object_id,
            entry.version_label,
            now,
        ),
    )

    # Update thread's updated_at to reflect new activity
    await db.execute("UPDATE objects SET updated_at = ? WHERE id = ?", (now, thread_id))
    await db.execute("UPDATE notes SET updated_at = ? WHERE id = ?", (now, thread_id))
    await db.commit()

    row = await db.execute_fetchall("SELECT * FROM thread_entries WHERE id = ?", (entry_id,))
    return await _entry_row_to_response(row[0])
