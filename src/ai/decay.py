"""Temporal Knowledge Decay — freshness scores that decay over time."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.database import get_db

logger = logging.getLogger("anvaya.ai.decay")

# Default decay rates per day by object type
DEFAULT_DECAY_RATES: dict[str, float] = {
    "note": 0.02,
    "decision": 0.01,
    "idea": 0.015,
    "project": 0.01,
    "meeting": 0.02,
    "daily": 0.03,
    "person": 0.005,
    "book": 0.005,
    "thread": 0.01,
}

# Freshness thresholds
STALE_THRESHOLD = 0.3
FRESH_THRESHOLD = 0.7


async def update_freshness() -> dict:
    """Update freshness scores for all objects based on time decay.

    For each object, decay freshness based on:
    - Time since last update (freshness_updated or updated_at)
    - Type-specific decay rates
    - Tag-specific decay rates (overrides type if present)

    Returns summary dict with counts.
    """
    db = await get_db()
    now = datetime.now(timezone.utc)
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    # Fetch all non-deleted objects with their freshness info
    rows = await db.execute_fetchall(
        """SELECT o.id, o.type, o.freshness, o.freshness_updated, o.updated_at
           FROM objects o
           WHERE o.deleted_at IS NULL"""
    )

    # Build a tag-based decay rate lookup (tag decay overrides type decay)
    tag_decay_rows = await db.execute_fetchall(
        """SELECT ot.object_id, MIN(t.decay_rate) as min_decay_rate
           FROM object_tags ot
           JOIN tags t ON ot.tag_id = t.id
           WHERE t.decay_rate IS NOT NULL
           GROUP BY ot.object_id"""
    )
    tag_decay_map = {r["object_id"]: r["min_decay_rate"] for r in tag_decay_rows}

    updated_count = 0
    newly_stale = 0

    for row in rows:
        object_id = row["id"]
        obj_type = row["type"]
        current_freshness = row["freshness"] if row["freshness"] is not None else 1.0

        # Determine the reference timestamp
        ref_time_str = row["freshness_updated"] or row["updated_at"]
        if not ref_time_str:
            continue

        try:
            ref_time = datetime.strptime(ref_time_str, "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            continue

        # Calculate days elapsed
        days_elapsed = (now - ref_time).total_seconds() / 86400.0
        if days_elapsed <= 0:
            continue

        # Get decay rate — tag-specific overrides type-specific
        if object_id in tag_decay_map:
            decay_rate = tag_decay_map[object_id]
        else:
            decay_rate = DEFAULT_DECAY_RATES.get(obj_type, 0.02)

        # Calculate new freshness: exponential decay
        # freshness = current * (1 - decay_rate) ^ days_since_last_update
        # But we only decay from the last freshness_updated, not compound from original
        new_freshness = current_freshness * ((1.0 - decay_rate) ** days_elapsed)

        # Clamp to [0, 1]
        new_freshness = max(0.0, min(1.0, new_freshness))

        # Only update if freshness changed meaningfully (> 0.001)
        if abs(new_freshness - current_freshness) > 0.001:
            was_fresh = current_freshness >= STALE_THRESHOLD
            is_stale = new_freshness < STALE_THRESHOLD

            await db.execute(
                "UPDATE objects SET freshness = ?, freshness_updated = ? WHERE id = ?",
                (round(new_freshness, 4), now_str, object_id),
            )
            updated_count += 1

            if was_fresh and is_stale:
                newly_stale += 1

    await db.commit()

    logger.info(
        "Freshness update: %d objects updated, %d newly stale",
        updated_count, newly_stale,
    )

    return {
        "updated": updated_count,
        "newly_stale": newly_stale,
        "timestamp": now_str,
    }


async def get_stale_objects(limit: int = 50) -> list[dict]:
    """Return objects that need review (freshness below threshold).

    Returns list of dicts with id, type, title, freshness, updated_at.
    """
    db = await get_db()

    rows = await db.execute_fetchall(
        """SELECT id, type, title, freshness, updated_at, freshness_updated
           FROM objects
           WHERE deleted_at IS NULL AND freshness < ?
           ORDER BY freshness ASC
           LIMIT ?""",
        (STALE_THRESHOLD, limit),
    )

    return [
        {
            "id": r["id"],
            "type": r["type"],
            "title": r["title"],
            "freshness": r["freshness"],
            "updated_at": r["updated_at"],
            "freshness_updated": r["freshness_updated"],
        }
        for r in rows
    ]


async def refresh_object(object_id: str) -> float:
    """Reset freshness of an object to 1.0 (user confirmed it's still current).

    Returns the new freshness value.
    """
    db = await get_db()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    result = await db.execute(
        "UPDATE objects SET freshness = 1.0, freshness_updated = ? WHERE id = ? AND deleted_at IS NULL",
        (now_str, object_id),
    )
    await db.commit()

    if result.rowcount == 0:
        raise ValueError(f"Object {object_id} not found")

    return 1.0
