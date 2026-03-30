"""Stats API endpoint — dashboard statistics and freshness analytics."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from src.auth import get_current_user
from src.database import get_db
from src.models import FreshnessReport, ObjectResponse, StatsResponse
from src.api.objects import _object_row_to_response

logger = logging.getLogger("anvaya.api.stats")

router = APIRouter(prefix="/api/v1", tags=["stats"])


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    _user: str | None = Depends(get_current_user),
) -> StatsResponse:
    """Return dashboard statistics."""
    db = await get_db()
    now = datetime.now(timezone.utc)
    week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")

    # Total counts
    total_notes_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM notes WHERE deleted_at IS NULL"
    )
    total_notes = total_notes_row[0]["cnt"]

    total_connections_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM connections"
    )
    total_connections = total_connections_row[0]["cnt"]

    total_tags_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM tags"
    )
    total_tags = total_tags_row[0]["cnt"]

    total_actions_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM action_items"
    )
    total_action_items = total_actions_row[0]["cnt"]

    # This week counts
    notes_week_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM notes WHERE deleted_at IS NULL AND created_at >= ?",
        (week_ago,),
    )
    notes_this_week = notes_week_row[0]["cnt"]

    connections_week_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM connections WHERE created_at >= ?",
        (week_ago,),
    )
    connections_this_week = connections_week_row[0]["cnt"]

    # Note type distribution
    type_rows = await db.execute_fetchall(
        "SELECT type, COUNT(*) as cnt FROM notes WHERE deleted_at IS NULL GROUP BY type"
    )
    note_types = {r["type"]: r["cnt"] for r in type_rows}

    # Streak days — consecutive days with at least 1 note, counting back from today
    streak_days = 0
    day_check = now.date()
    while True:
        day_str = day_check.strftime("%Y-%m-%d")
        day_notes = await db.execute_fetchall(
            "SELECT COUNT(*) as cnt FROM notes WHERE deleted_at IS NULL AND date(created_at) = ?",
            (day_str,),
        )
        if day_notes[0]["cnt"] > 0:
            streak_days += 1
            day_check -= timedelta(days=1)
        else:
            break
        if streak_days > 365:  # safety limit
            break

    # Daily counts for last 30 days (calendar heatmap)
    thirty_ago = (now - timedelta(days=30)).strftime("%Y-%m-%d")
    daily_rows = await db.execute_fetchall(
        """SELECT date(created_at) as day, COUNT(*) as count
           FROM notes
           WHERE deleted_at IS NULL AND date(created_at) >= ?
           GROUP BY date(created_at)
           ORDER BY day""",
        (thirty_ago,),
    )
    daily_counts = [{"date": r["day"], "count": r["count"]} for r in daily_rows]

    # Recent activity — last 10 created/updated notes
    recent_rows = await db.execute_fetchall(
        """SELECT id, title, type, updated_at, created_at
           FROM notes
           WHERE deleted_at IS NULL
           ORDER BY updated_at DESC
           LIMIT 10"""
    )
    recent_activity = [
        {
            "id": r["id"],
            "title": r["title"],
            "type": r["type"],
            "updated_at": r["updated_at"],
            "created_at": r["created_at"],
        }
        for r in recent_rows
    ]

    return StatsResponse(
        total_notes=total_notes,
        total_connections=total_connections,
        total_tags=total_tags,
        total_action_items=total_action_items,
        notes_this_week=notes_this_week,
        connections_this_week=connections_this_week,
        streak_days=streak_days,
        note_types=note_types,
        daily_counts=daily_counts,
        recent_activity=recent_activity,
    )


@router.get("/analytics/freshness", response_model=FreshnessReport)
async def freshness_analytics(
    _user: str | None = Depends(get_current_user),
) -> FreshnessReport:
    """Return knowledge freshness analytics across all objects."""
    db = await get_db()

    # Total objects
    total_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM objects WHERE deleted_at IS NULL"
    )
    total_objects = total_row[0]["cnt"]

    if total_objects == 0:
        return FreshnessReport()

    # Fresh (>= 0.7), aging (0.3-0.7), stale (< 0.3)
    fresh_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM objects WHERE deleted_at IS NULL AND freshness >= 0.7"
    )
    fresh_count = fresh_row[0]["cnt"]

    stale_row = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM objects WHERE deleted_at IS NULL AND freshness < 0.3"
    )
    stale_count = stale_row[0]["cnt"]

    aging_count = total_objects - fresh_count - stale_count

    # Average freshness
    avg_row = await db.execute_fetchall(
        "SELECT AVG(freshness) as avg_f FROM objects WHERE deleted_at IS NULL"
    )
    avg_freshness = round(avg_row[0]["avg_f"] or 1.0, 4)

    # Stale objects list (top 20)
    stale_rows = await db.execute_fetchall(
        """SELECT * FROM objects
           WHERE deleted_at IS NULL AND freshness < 0.3
           ORDER BY freshness ASC
           LIMIT 20"""
    )
    stale_objects = [await _object_row_to_response(r, include_tags=False) for r in stale_rows]

    return FreshnessReport(
        total_objects=total_objects,
        fresh_count=fresh_count,
        aging_count=aging_count,
        stale_count=stale_count,
        stale_objects=stale_objects,
        avg_freshness=avg_freshness,
    )


@router.post("/analytics/freshness/update")
async def trigger_freshness_update(
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Manually trigger freshness decay update for all objects."""
    from src.ai.decay import update_freshness

    result = await update_freshness()
    return result


@router.post("/analytics/freshness/{object_id}/refresh")
async def refresh_object_freshness(
    object_id: str,
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Reset an object's freshness to 1.0 (user confirms it's still current)."""
    from src.ai.decay import refresh_object

    try:
        new_freshness = await refresh_object(object_id)
        return {"object_id": object_id, "freshness": new_freshness}
    except ValueError:
        raise HTTPException(status_code=404, detail="Object not found")
