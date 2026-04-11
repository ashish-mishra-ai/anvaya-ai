"""Proactive Insight Engine — surface insights the user didn't ask for.

Runs on note creation or on-demand to find:
1. Contradictions with existing notes
2. Stale commitments (action items past due, promises unfulfilled)
3. Unexpected connections (graph paths the user hasn't explored)
4. Knowledge gaps (topics mentioned but never explored)
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from src.database import get_db

logger = logging.getLogger("anvaya.ai.proactive")


async def generate_insights(limit: int = 10) -> list[dict]:
    """Generate proactive insights from the note graph.

    Returns list of insights:
    [{id, type, title, description, related_notes, priority, created_at}]
    """
    db = await get_db()
    now = datetime.now(UTC)
    insights: list[dict] = []

    # 1. Stale action items (overdue)
    overdue = await db.execute_fetchall(
        """SELECT ai.id, ai.text, ai.due_date, ai.status, n.title as note_title, n.id as note_id
           FROM action_items ai
           JOIN notes n ON n.id = ai.note_id
           WHERE ai.status != 'done' AND ai.due_date IS NOT NULL
             AND ai.due_date < ? AND n.deleted_at IS NULL
           ORDER BY ai.due_date ASC LIMIT 5""",
        (now.strftime("%Y-%m-%d"),),
    )
    for item in overdue:
        insights.append(
            {
                "id": str(uuid.uuid4()),
                "type": "stale_commitment",
                "title": f"Overdue: {item['text'][:60]}",
                "description": f'From "{item["note_title"]}" — due {item["due_date"]}, still {item["status"]}',
                "related_notes": [{"id": item["note_id"], "title": item["note_title"]}],
                "priority": "high",
                "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 2. Weak connections that might be significant
    # Find note pairs with low-but-nonzero connection strength
    weak_connections = await db.execute_fetchall(
        """SELECT c.source_note_id, c.target_note_id, c.strength, c.explanation,
                  n1.title as source_title, n2.title as target_title
           FROM connections c
           JOIN notes n1 ON n1.id = c.source_note_id
           JOIN notes n2 ON n2.id = c.target_note_id
           WHERE c.strength BETWEEN 0.28 AND 0.38
             AND c.explanation IS NOT NULL AND c.explanation != ''
             AND n1.deleted_at IS NULL AND n2.deleted_at IS NULL
           ORDER BY c.strength DESC LIMIT 3""",
    )
    for conn in weak_connections:
        insights.append(
            {
                "id": str(uuid.uuid4()),
                "type": "hidden_connection",
                "title": f"Hidden link: {conn['source_title'][:30]} ↔ {conn['target_title'][:30]}",
                "description": f"Weak but potentially interesting connection (strength {conn['strength']:.0%}): {conn['explanation']}",
                "related_notes": [
                    {"id": conn["source_note_id"], "title": conn["source_title"]},
                    {"id": conn["target_note_id"], "title": conn["target_title"]},
                ],
                "priority": "medium",
                "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 3. Orphan notes (no connections)
    orphans = await db.execute_fetchall(
        """SELECT n.id, n.title, n.created_at FROM notes n
           WHERE n.deleted_at IS NULL
             AND n.id NOT IN (
                 SELECT source_note_id FROM connections
                 UNION SELECT target_note_id FROM connections
             )
           ORDER BY n.created_at DESC LIMIT 3""",
    )
    for orphan in orphans:
        insights.append(
            {
                "id": str(uuid.uuid4()),
                "type": "orphan_note",
                "title": f"Isolated: {orphan['title'][:50]}",
                "description": "This note has no connections to other notes. Consider linking it or it may get forgotten.",
                "related_notes": [{"id": orphan["id"], "title": orphan["title"]}],
                "priority": "low",
                "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 4. Notes not updated in 30+ days with high connection count
    stale_hubs = await db.execute_fetchall(
        """SELECT n.id, n.title, n.updated_at, COUNT(c.id) as conn_count
           FROM notes n
           JOIN connections c ON (c.source_note_id = n.id OR c.target_note_id = n.id)
           WHERE n.deleted_at IS NULL
             AND n.updated_at < ?
           GROUP BY n.id
           HAVING conn_count >= 3
           ORDER BY conn_count DESC LIMIT 3""",
        ((now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S"),),
    )
    for hub in stale_hubs:
        insights.append(
            {
                "id": str(uuid.uuid4()),
                "type": "stale_hub",
                "title": f"Stale hub: {hub['title'][:50]}",
                "description": f"Connected to {hub['conn_count']} other notes but not updated since {hub['updated_at'][:10]}. May need a refresh.",
                "related_notes": [{"id": hub["id"], "title": hub["title"]}],
                "priority": "medium",
                "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    # 5. Entity mentions trending up (mentioned 3+ times recently)
    try:
        recent_entities = await db.execute_fetchall(
            """SELECT e.name, e.type, e.mention_count, COUNT(em.note_id) as recent_mentions
               FROM entities e
               JOIN entity_mentions em ON em.entity_id = e.id
               WHERE em.created_at > ?
               GROUP BY e.id
               HAVING recent_mentions >= 2
               ORDER BY recent_mentions DESC LIMIT 3""",
            ((now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S"),),
        )
        for ent in recent_entities:
            insights.append(
                {
                    "id": str(uuid.uuid4()),
                    "type": "trending_entity",
                    "title": f"Trending: {ent['name']} ({ent['type']})",
                    "description": f"Mentioned in {ent['recent_mentions']} notes this week (total: {ent['mention_count']}x). This seems important right now.",
                    "related_notes": [],
                    "priority": "low",
                    "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
    except Exception:
        pass  # Entity table might not exist yet

    # Sort by priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    insights.sort(key=lambda x: priority_order.get(x["priority"], 3))

    return insights[:limit]
