"""Triage API — inbox and manual triage overrides."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import (
    ObjectListResponse,
    ObjectResponse,
    TriageResult,
    TriageUpdate,
)
from src.api.objects import _object_row_to_response

router = APIRouter(prefix="/api/v1", tags=["triage"])


@router.get("/triage/inbox", response_model=ObjectListResponse)
async def triage_inbox(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    _user: str | None = Depends(get_current_user),
) -> ObjectListResponse:
    """Get untriaged objects (triage_status IS NULL)."""
    db = await get_db()
    offset = (page - 1) * per_page

    count_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM objects WHERE triage_status IS NULL AND deleted_at IS NULL"
    )
    total = count_row[0]["cnt"]

    rows = await db.execute_fetchall(
        """SELECT * FROM objects
           WHERE triage_status IS NULL AND deleted_at IS NULL
           ORDER BY created_at DESC
           LIMIT ? OFFSET ?""",
        (per_page, offset),
    )

    objects = [await _object_row_to_response(r) for r in rows]
    return ObjectListResponse(objects=objects, total=total, page=page, per_page=per_page)


@router.put("/triage/{object_id}", response_model=ObjectResponse)
async def set_triage_status(
    object_id: str,
    triage: TriageUpdate,
    _user: str | None = Depends(get_current_user),
) -> ObjectResponse:
    """Manually set triage status for an object (overrides AI)."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT * FROM objects WHERE id = ? AND deleted_at IS NULL", (object_id,)
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Object not found")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "UPDATE objects SET triage_status = ?, updated_at = ? WHERE id = ?",
        (triage.triage_status.value, now, object_id),
    )
    await db.commit()

    row = await db.execute_fetchall("SELECT * FROM objects WHERE id = ?", (object_id,))
    return await _object_row_to_response(row[0])


@router.post("/triage/{object_id}/auto", response_model=TriageResult)
async def auto_triage_object(
    object_id: str,
    background_tasks: BackgroundTasks,
    _user: str | None = Depends(get_current_user),
) -> TriageResult:
    """Trigger AI triage for a specific object."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT id FROM objects WHERE id = ? AND deleted_at IS NULL", (object_id,)
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Object not found")

    from src.ai.triage import triage_object

    result = await triage_object(object_id)

    return TriageResult(
        object_id=object_id,
        triage_status=result["triage_status"] or "file",
        action_items=result["action_items"],
        reasoning=result["reasoning"],
    )
