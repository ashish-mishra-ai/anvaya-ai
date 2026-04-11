"""Cognitive Memory — memory tiers with decay, promotion, and spreading activation.

Models human memory:
- Sensory: temporary notes (ideas, quick captures) — decay fast
- Episodic: event-based notes (meetings, incidents) — decay slowly
- Semantic: permanent knowledge (ADRs, strategies) — persist forever
- Procedural: how-to/runbook notes — persist forever

Notes auto-promote based on access patterns:
  sensory → episodic (accessed 3+ times)
  episodic → semantic (accessed 5+ times OR starred)

Spreading activation: accessing a note pre-warms connected notes,
boosting their relevance in subsequent searches.
"""

from __future__ import annotations

import logging
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from src.database import get_db

logger = logging.getLogger("anvaya.ai.memory")

# Memory tier configuration
TIER_CONFIG = {
    "sensory": {"decay_rate": 0.05, "half_life_days": 14},    # Fast decay
    "episodic": {"decay_rate": 0.02, "half_life_days": 60},   # Slow decay
    "semantic": {"decay_rate": 0.0, "half_life_days": None},   # No decay
    "procedural": {"decay_rate": 0.0, "half_life_days": None}, # No decay
}

# Note type → initial tier mapping
TYPE_TO_TIER = {
    "note": "sensory",
    "idea": "sensory",
    "meeting": "episodic",
    "decision": "semantic",
    "research": "episodic",
    "journal": "episodic",
}


def classify_tier(note_type: str, is_favorite: bool = False) -> str:
    """Determine initial memory tier for a note based on its type."""
    if is_favorite:
        return "semantic"  # Starred = permanent
    return TYPE_TO_TIER.get(note_type, "sensory")


async def get_memory_stats() -> dict:
    """Get memory tier statistics."""
    db = await get_db()

    stats = {}
    for tier in TIER_CONFIG:
        rows = await db.execute_fetchall(
            "SELECT COUNT(*) as count FROM notes WHERE deleted_at IS NULL AND memory_tier = ?",
            (tier,),
        )
        stats[tier] = rows[0]["count"] if rows else 0

    # Notes without tier assigned
    unassigned = await db.execute_fetchall(
        "SELECT COUNT(*) as count FROM notes WHERE deleted_at IS NULL AND (memory_tier IS NULL OR memory_tier = '')",
    )
    stats["unassigned"] = unassigned[0]["count"] if unassigned else 0

    return stats


async def run_decay() -> dict:
    """Run memory decay on all notes.

    Reduces freshness/activation based on tier-specific decay rates.
    Returns summary of changes.
    """
    db = await get_db()
    now = datetime.now(timezone.utc)
    changes = {"decayed": 0, "promoted": 0}

    # Get all notes with memory tiers
    rows = await db.execute_fetchall(
        """SELECT id, memory_tier, access_count, activation, updated_at, is_favorite
           FROM notes WHERE deleted_at IS NULL"""
    )

    for row in rows:
        tier = row["memory_tier"] or "sensory"
        config = TIER_CONFIG.get(tier, TIER_CONFIG["sensory"])

        if config["decay_rate"] == 0:
            continue  # No decay for semantic/procedural

        # Calculate decay based on time since last update
        try:
            updated_str = row["updated_at"] or ""
            if updated_str:
                updated = datetime.fromisoformat(updated_str.replace("Z", "+00:00"))
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=timezone.utc)
            else:
                continue
        except (ValueError, AttributeError):
            continue

        days_since = (now - updated).total_seconds() / 86400
        decay = config["decay_rate"] * days_since
        current_activation = row["activation"] or 1.0
        new_activation = max(0.01, current_activation - decay)

        if abs(new_activation - current_activation) > 0.001:
            await db.execute(
                "UPDATE notes SET activation = ? WHERE id = ?",
                (new_activation, row["id"]),
            )
            changes["decayed"] += 1

        # Auto-promotion check
        access_count = row["access_count"] or 0
        promoted = False

        if tier == "sensory" and (access_count >= 3 or row["is_favorite"]):
            await db.execute(
                "UPDATE notes SET memory_tier = 'episodic' WHERE id = ?", (row["id"],)
            )
            promoted = True

        elif tier == "episodic" and (access_count >= 5 or row["is_favorite"]):
            await db.execute(
                "UPDATE notes SET memory_tier = 'semantic' WHERE id = ?", (row["id"],)
            )
            promoted = True

        if promoted:
            changes["promoted"] += 1

    await db.commit()
    logger.info("Memory decay: %d decayed, %d promoted", changes["decayed"], changes["promoted"])
    return changes


async def record_access(note_id: str) -> None:
    """Record a note access — increment counter and boost activation.

    Also triggers spreading activation to connected notes.
    """
    db = await get_db()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    # Boost the accessed note
    try:
        await db.execute(
            """UPDATE notes SET
                access_count = COALESCE(access_count, 0) + 1,
                activation = MIN(1.0, COALESCE(activation, 0.5) + 0.2),
                last_accessed = ?
               WHERE id = ?""",
            (now, note_id),
        )
    except Exception as e:
        # Column may not exist in old DBs
        logger.debug("record_access update failed (column may not exist): %s", e)
        return

    # Spreading activation: boost connected notes (diminished)
    neighbors = await db.execute_fetchall(
        """SELECT target_note_id as neighbor, strength FROM connections
           WHERE source_note_id = ?
           UNION
           SELECT source_note_id as neighbor, strength FROM connections
           WHERE target_note_id = ?""",
        (note_id, note_id),
    )

    for n in neighbors:
        boost = 0.05 * n["strength"]  # Small boost proportional to connection strength
        await db.execute(
            """UPDATE notes SET
                activation = MIN(1.0, COALESCE(activation, 0.5) + ?)
               WHERE id = ?""",
            (boost, n["neighbor"]),
        )

    await db.commit()


async def get_activated_notes(limit: int = 10) -> list[dict]:
    """Get notes ordered by activation level (highest first).

    These are the notes most "alive" in the user's memory graph.
    """
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT id, title, type, memory_tier, activation, access_count, last_accessed
           FROM notes
           WHERE deleted_at IS NULL
           ORDER BY COALESCE(activation, 0.5) DESC
           LIMIT ?""",
        (limit,),
    )
    return [dict(r) for r in rows]


async def initialize_tiers() -> dict:
    """Initialize memory tiers for all notes that don't have one."""
    db = await get_db()

    rows = await db.execute_fetchall(
        "SELECT id, type, is_favorite FROM notes WHERE deleted_at IS NULL AND (memory_tier IS NULL OR memory_tier = '')"
    )

    count = 0
    for row in rows:
        tier = classify_tier(row["type"], row["is_favorite"])
        await db.execute(
            "UPDATE notes SET memory_tier = ?, activation = 0.5 WHERE id = ?",
            (tier, row["id"]),
        )
        count += 1

    await db.commit()
    logger.info("Initialized memory tiers for %d notes", count)
    return {"initialized": count}
