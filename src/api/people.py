"""People API — person objects with interaction tracking."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth import get_current_user
from src.database import get_db
from src.models import (
    ActionItemResponse,
    ObjectResponse,
    PersonDetailResponse,
    PersonResponse,
)
from src.api.objects import _object_row_to_response

router = APIRouter(prefix="/api/v1", tags=["people"])


async def _person_row_to_response(row: dict, interaction_count: int = 0) -> PersonResponse:
    metadata = row.get("metadata", "{}")
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except (json.JSONDecodeError, TypeError):
            metadata = {}
    return PersonResponse(
        id=row["id"],
        name=row["name"],
        role=row.get("role"),
        org=row.get("org"),
        email=row.get("email"),
        metadata=metadata if metadata else {},
        created_at=row["created_at"],
        interaction_count=interaction_count,
    )


@router.get("/people", response_model=list[PersonResponse])
async def list_people(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    _user: str | None = Depends(get_current_user),
) -> list[PersonResponse]:
    """List all people with interaction counts."""
    db = await get_db()
    offset = (page - 1) * per_page

    rows = await db.execute_fetchall(
        """SELECT p.*,
                  (SELECT COUNT(*) FROM note_people np WHERE np.person_id = p.id) +
                  (SELECT COUNT(*) FROM object_people op WHERE op.person_id = p.id) as interaction_count
           FROM people p
           ORDER BY interaction_count DESC, p.name ASC
           LIMIT ? OFFSET ?""",
        (per_page, offset),
    )

    results = []
    for r in rows:
        count = r["interaction_count"] if r["interaction_count"] else 0
        results.append(await _person_row_to_response(r, interaction_count=count))
    return results


@router.get("/people/{person_id}", response_model=PersonDetailResponse)
async def get_person(
    person_id: str,
    _user: str | None = Depends(get_current_user),
) -> PersonDetailResponse:
    """Get a person with linked meetings, notes, and action items."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT * FROM people WHERE id = ?", (person_id,)
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Person not found")

    # Get interaction count
    count_row = await db.execute_fetchall(
        """SELECT
               (SELECT COUNT(*) FROM note_people np WHERE np.person_id = ?) +
               (SELECT COUNT(*) FROM object_people op WHERE op.person_id = ?) as cnt""",
        (person_id, person_id),
    )
    interaction_count = count_row[0]["cnt"] if count_row else 0
    person = await _person_row_to_response(rows[0], interaction_count=interaction_count)

    # Get linked meetings (from objects table — type='meeting')
    meeting_rows = await db.execute_fetchall(
        """SELECT o.* FROM objects o
           JOIN object_people op ON o.id = op.object_id
           WHERE op.person_id = ? AND o.type = 'meeting' AND o.deleted_at IS NULL
           ORDER BY o.created_at DESC
           LIMIT 20""",
        (person_id,),
    )
    # Fallback to notes table if no object_people links
    if not meeting_rows:
        meeting_rows = await db.execute_fetchall(
            """SELECT o.* FROM objects o
               JOIN note_people np ON o.id = np.note_id
               WHERE np.person_id = ? AND o.type = 'meeting' AND o.deleted_at IS NULL
               ORDER BY o.created_at DESC
               LIMIT 20""",
            (person_id,),
        )
    meetings = [await _object_row_to_response(r) for r in meeting_rows]

    # Get linked notes (non-meeting objects)
    note_rows = await db.execute_fetchall(
        """SELECT o.* FROM objects o
           JOIN object_people op ON o.id = op.object_id
           WHERE op.person_id = ? AND o.type != 'meeting' AND o.deleted_at IS NULL
           ORDER BY o.created_at DESC
           LIMIT 20""",
        (person_id,),
    )
    if not note_rows:
        note_rows = await db.execute_fetchall(
            """SELECT o.* FROM objects o
               JOIN note_people np ON o.id = np.note_id
               WHERE np.person_id = ? AND o.type != 'meeting' AND o.deleted_at IS NULL
               ORDER BY o.created_at DESC
               LIMIT 20""",
            (person_id,),
        )
    notes = [await _object_row_to_response(r) for r in note_rows]

    # Get action items linked to this person's objects
    linked_obj_ids = [m.id for m in meetings] + [n.id for n in notes]
    action_items: list[ActionItemResponse] = []
    if linked_obj_ids:
        placeholders = ",".join("?" * len(linked_obj_ids))
        ai_rows = await db.execute_fetchall(
            f"""SELECT ai.*, n.title as note_title
                FROM action_items ai
                LEFT JOIN notes n ON ai.note_id = n.id
                WHERE ai.note_id IN ({placeholders})
                ORDER BY ai.created_at DESC
                LIMIT 20""",
            linked_obj_ids,
        )
        action_items = [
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
            for r in ai_rows
        ]

    return PersonDetailResponse(
        person=person,
        meetings=meetings,
        notes=notes,
        action_items=action_items,
    )
