"""Action items API endpoints."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import ActionItemCreate, ActionItemResponse, ActionItemUpdate

router = APIRouter(prefix="/api/v1", tags=["actions"])


@router.get("/actions", response_model=list[ActionItemResponse])
async def list_actions(
    status: str | None = None,
    note_id: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    _user: str | None = Depends(get_current_user),
) -> list[ActionItemResponse]:
    """List action items with optional filters."""
    db = await get_db()
    conditions = ["1=1"]
    params: list = []

    if status:
        conditions.append("a.status = ?")
        params.append(status)
    if note_id:
        conditions.append("a.note_id = ?")
        params.append(note_id)

    where = " AND ".join(conditions)
    rows = await db.execute_fetchall(
        f"""SELECT a.*, n.title as note_title
            FROM action_items a
            LEFT JOIN notes n ON a.note_id = n.id
            WHERE {where}
            ORDER BY a.created_at DESC
            LIMIT ?""",
        params + [limit],
    )

    return [
        ActionItemResponse(
            id=r["id"],
            note_id=r["note_id"],
            text=r["text"],
            assignee=r["assignee"],
            due_date=r["due_date"],
            status=r["status"],
            created_at=r["created_at"],
            note_title=r["note_title"],
        )
        for r in rows
    ]


@router.post("/actions", response_model=ActionItemResponse, status_code=201)
async def create_action(
    action: ActionItemCreate,
    _user: str | None = Depends(get_current_user),
) -> ActionItemResponse:
    """Create a new action item."""
    db = await get_db()
    action_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """INSERT INTO action_items (id, note_id, text, assignee, due_date, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'todo', ?)""",
        (action_id, action.note_id, action.text, action.assignee, action.due_date, now),
    )
    await db.commit()

    # Fetch with note title
    rows = await db.execute_fetchall(
        """SELECT a.*, n.title as note_title
           FROM action_items a LEFT JOIN notes n ON a.note_id = n.id
           WHERE a.id = ?""",
        (action_id,),
    )
    r = rows[0]
    return ActionItemResponse(
        id=r["id"],
        note_id=r["note_id"],
        text=r["text"],
        assignee=r["assignee"],
        due_date=r["due_date"],
        status=r["status"],
        created_at=r["created_at"],
        note_title=r["note_title"],
    )


@router.put("/actions/{action_id}", response_model=ActionItemResponse)
async def update_action(
    action_id: str,
    update: ActionItemUpdate,
    _user: str | None = Depends(get_current_user),
) -> ActionItemResponse:
    """Update an action item."""
    db = await get_db()
    existing = await db.execute_fetchall("SELECT * FROM action_items WHERE id = ?", (action_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Action item not found")

    fields = []
    params: list = []
    if update.text is not None:
        fields.append("text = ?")
        params.append(update.text)
    if update.assignee is not None:
        fields.append("assignee = ?")
        params.append(update.assignee)
    if update.due_date is not None:
        fields.append("due_date = ?")
        params.append(update.due_date)
    if update.status is not None:
        fields.append("status = ?")
        params.append(update.status.value)

    if not fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(action_id)
    await db.execute(f"UPDATE action_items SET {', '.join(fields)} WHERE id = ?", params)
    await db.commit()

    rows = await db.execute_fetchall(
        """SELECT a.*, n.title as note_title
           FROM action_items a LEFT JOIN notes n ON a.note_id = n.id
           WHERE a.id = ?""",
        (action_id,),
    )
    r = rows[0]
    return ActionItemResponse(
        id=r["id"],
        note_id=r["note_id"],
        text=r["text"],
        assignee=r["assignee"],
        due_date=r["due_date"],
        status=r["status"],
        created_at=r["created_at"],
        note_title=r["note_title"],
    )


@router.delete("/actions/{action_id}", status_code=204)
async def delete_action(
    action_id: str,
    _user: str | None = Depends(get_current_user),
) -> None:
    """Delete an action item."""
    db = await get_db()
    result = await db.execute("DELETE FROM action_items WHERE id = ?", (action_id,))
    await db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Action item not found")
