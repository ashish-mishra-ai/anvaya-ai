"""Morning Brief — daily proactive intelligence digest."""

from __future__ import annotations

import contextlib
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.morning_brief")


async def generate_morning_brief() -> dict:
    """Generate today's morning brief with proactive intelligence.

    Collects:
    - Today's stats (notes created, connections discovered)
    - Overdue action items
    - Recently discovered connections (last 24h)
    - Stale ideas (seed status, not reviewed in 7+ days)
    - Objects with low freshness (< 0.3)

    Synthesizes everything via LLM into a readable morning brief.
    Stores result as a digest record (type='morning_brief').
    """
    cfg = get_config()
    db = await get_db()
    now = datetime.now(UTC)
    today = now.strftime("%Y-%m-%d")
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")

    # ---------- Gather data ----------

    # 1. Today's stats — notes/objects created today
    notes_today = await db.execute_fetchall(
        """SELECT id, title, type, created_at FROM notes
           WHERE deleted_at IS NULL AND date(created_at) = ?
           ORDER BY created_at DESC""",
        (today,),
    )

    objects_today = await db.execute_fetchall(
        """SELECT id, title, type, created_at FROM objects
           WHERE deleted_at IS NULL AND date(created_at) = ?
           ORDER BY created_at DESC""",
        (today,),
    )

    # 2. Connections discovered in the last 24h
    recent_connections = await db.execute_fetchall(
        """SELECT c.id, c.source_note_id, c.target_note_id, c.type,
                  c.strength, c.explanation, c.created_at,
                  n1.title as source_title, n2.title as target_title
           FROM connections c
           LEFT JOIN notes n1 ON c.source_note_id = n1.id
           LEFT JOIN notes n2 ON c.target_note_id = n2.id
           WHERE c.created_at >= ?
           ORDER BY c.strength DESC LIMIT 20""",
        (yesterday,),
    )

    # 3. Overdue action items
    overdue_actions = await db.execute_fetchall(
        """SELECT a.id, a.text, a.assignee, a.due_date, a.status, a.note_id,
                  n.title as note_title
           FROM action_items a
           LEFT JOIN notes n ON a.note_id = n.id
           WHERE a.status = 'todo' AND a.due_date IS NOT NULL AND a.due_date < ?
           ORDER BY a.due_date""",
        (today,),
    )

    # Also get pending (not overdue) action items for context
    pending_actions = await db.execute_fetchall(
        """SELECT a.id, a.text, a.assignee, a.due_date, a.status
           FROM action_items a
           WHERE a.status = 'todo'
           ORDER BY a.due_date NULLS LAST LIMIT 10"""
    )

    # 4. Stale ideas — seed status, not updated in 7+ days
    stale_ideas = await db.execute_fetchall(
        """SELECT id, title, content, metadata, created_at, updated_at
           FROM objects
           WHERE type = 'idea' AND deleted_at IS NULL
             AND json_extract(metadata, '$.status') = 'seed'
             AND updated_at < ?
           ORDER BY updated_at LIMIT 10""",
        (week_ago,),
    )

    # Also check notes table for ideas if objects table is sparse
    if not stale_ideas:
        stale_ideas = await db.execute_fetchall(
            """SELECT id, title, content, created_at, updated_at
               FROM notes
               WHERE type = 'idea' AND deleted_at IS NULL
                 AND updated_at < ?
               ORDER BY updated_at LIMIT 10""",
            (week_ago,),
        )

    # 5. Low freshness objects (< 0.3) — stale knowledge
    stale_objects = await db.execute_fetchall(
        """SELECT id, title, type, freshness, freshness_updated, updated_at
           FROM objects
           WHERE deleted_at IS NULL AND freshness < 0.3
           ORDER BY freshness ASC LIMIT 10"""
    )

    # ---------- Build LLM context ----------

    sections = []

    # Stats section
    sections.append(f"## Today's Activity ({today})")
    if notes_today:
        sections.append(f"Notes created today: {len(notes_today)}")
        for n in notes_today[:5]:
            sections.append(f"  - [{n['type']}] {n['title']}")
    else:
        sections.append("No notes created yet today.")

    if objects_today:
        sections.append(f"Objects created today: {len(objects_today)}")
        for o in objects_today[:5]:
            sections.append(f"  - [{o['type']}] {o['title']}")

    sections.append(f"\nNew connections discovered (last 24h): {len(recent_connections)}")
    if recent_connections:
        for c in recent_connections[:5]:
            src = c["source_title"] or c["source_note_id"][:8]
            tgt = c["target_title"] or c["target_note_id"][:8]
            sections.append(f'  - "{src}" ↔ "{tgt}" (strength: {c["strength"]:.2f})')

    # Overdue actions
    if overdue_actions:
        sections.append(f"\n## ⚠️ Overdue Action Items ({len(overdue_actions)})")
        for a in overdue_actions:
            assignee = f" [{a['assignee']}]" if a["assignee"] else ""
            note_ctx = f" (from: {a['note_title']})" if a.get("note_title") else ""
            sections.append(f"  - {a['text']}{assignee} — due {a['due_date']}{note_ctx}")

    # Pending actions
    if pending_actions:
        sections.append(f"\n## Pending Action Items ({len(pending_actions)})")
        for a in pending_actions[:5]:
            due = f" — due {a['due_date']}" if a["due_date"] else ""
            sections.append(f"  - {a['text']}{due}")

    # Stale ideas
    if stale_ideas:
        sections.append(f"\n## 🌱 Ideas Needing Attention ({len(stale_ideas)})")
        for idea in stale_ideas:
            updated = idea.get("updated_at", idea.get("created_at", "unknown"))
            sections.append(f'  - "{idea["title"]}" — last updated {updated}')

    # Low freshness
    if stale_objects:
        sections.append(f"\n## 📉 Stale Knowledge (freshness < 0.3) ({len(stale_objects)})")
        for obj in stale_objects:
            sections.append(f'  - [{obj["type"]}] "{obj["title"]}" — freshness {obj["freshness"]:.2f}')

    context = "\n".join(sections)

    # ---------- Synthesize with LLM ----------

    prompt = f"""You are Anvaya, a personal knowledge assistant. Generate a concise, actionable morning brief.

Here is today's data:

{context}

Create a morning brief with these sections:
1. **Good morning** — a warm, brief greeting with date
2. **Quick Stats** — numbers at a glance
3. **Priorities** — top things to focus on (overdue items first)
4. **Connections & Insights** — interesting new connections discovered
5. **Ideas to Revisit** — stale ideas worth another look
6. **Knowledge Maintenance** — stale items that need updating

Be concise, warm, and actionable. Use markdown formatting. Skip sections that have no data."""

    brief_content: str
    try:
        from litellm import acompletion

        provider = cfg.ai.provider
        model_name = cfg.ai.model

        if provider == "ollama":
            model = f"ollama/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a helpful personal knowledge assistant.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_base=cfg.ai.api_base,
                temperature=0.5,
                max_tokens=2000,
            )
        else:
            model = f"{provider}/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a helpful personal knowledge assistant.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_key=cfg.ai.api_key,
                temperature=0.5,
                max_tokens=2000,
            )

        brief_content = response.choices[0].message.content.strip()
    except Exception as e:
        logger.error("LLM synthesis for morning brief failed: %s", e)
        # Fallback: return raw structured data without LLM synthesis
        brief_content = f"# Morning Brief — {today}\n\n{context}"

    # ---------- Build structured data ----------

    structured = {
        "date": today,
        "stats": {
            "notes_created_today": len(notes_today),
            "objects_created_today": len(objects_today),
            "connections_last_24h": len(recent_connections),
            "overdue_actions": len(overdue_actions),
            "pending_actions": len(pending_actions),
            "stale_ideas": len(stale_ideas),
            "stale_objects": len(stale_objects),
        },
        "overdue_actions": [
            {
                "id": a["id"],
                "text": a["text"],
                "assignee": a["assignee"],
                "due_date": a["due_date"],
                "note_title": a.get("note_title"),
            }
            for a in overdue_actions
        ],
        "recent_connections": [
            {
                "source_title": c["source_title"] or c["source_note_id"],
                "target_title": c["target_title"] or c["target_note_id"],
                "strength": c["strength"],
                "type": c["type"],
            }
            for c in recent_connections[:10]
        ],
        "stale_ideas": [{"id": i["id"], "title": i["title"]} for i in stale_ideas],
        "stale_objects": [
            {"id": o["id"], "title": o["title"], "type": o["type"], "freshness": o["freshness"]} for o in stale_objects
        ],
    }

    # ---------- Store as digest ----------

    digest_id = str(uuid.uuid4())
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """INSERT INTO digests (id, type, title, content, metadata, period_start, period_end, created_at)
           VALUES (?, 'morning_brief', ?, ?, ?, ?, ?, ?)""",
        (
            digest_id,
            f"Morning Brief — {today}",
            brief_content,
            json.dumps(structured),
            today,
            today,
            now_str,
        ),
    )
    await db.commit()

    logger.info("Generated morning brief %s for %s", digest_id, today)

    return {
        "id": digest_id,
        "date": today,
        "title": f"Morning Brief — {today}",
        "content": brief_content,
        "data": structured,
        "created_at": now_str,
    }


async def get_todays_brief() -> dict | None:
    """Check if a morning brief already exists for today."""
    db = await get_db()
    today = datetime.now(UTC).strftime("%Y-%m-%d")

    rows = await db.execute_fetchall(
        """SELECT id, title, content, metadata, created_at
           FROM digests
           WHERE type = 'morning_brief' AND period_start = ?
           ORDER BY created_at DESC LIMIT 1""",
        (today,),
    )

    if not rows:
        return None

    r = rows[0]
    data = {}
    if r["metadata"]:
        with contextlib.suppress(json.JSONDecodeError, TypeError):
            data = json.loads(r["metadata"])

    return {
        "id": r["id"],
        "date": today,
        "title": r["title"],
        "content": r["content"],
        "data": data,
        "created_at": r["created_at"],
    }


async def get_brief_history(limit: int = 30) -> list[dict]:
    """Get past morning briefs."""
    db = await get_db()

    rows = await db.execute_fetchall(
        """SELECT id, title, content, metadata, period_start, created_at
           FROM digests
           WHERE type = 'morning_brief'
           ORDER BY created_at DESC LIMIT ?""",
        (limit,),
    )

    result = []
    for r in rows:
        data = {}
        if r["metadata"]:
            with contextlib.suppress(json.JSONDecodeError, TypeError):
                data = json.loads(r["metadata"])
        result.append(
            {
                "id": r["id"],
                "date": r["period_start"],
                "title": r["title"],
                "content": r["content"],
                "data": data,
                "created_at": r["created_at"],
            }
        )

    return result
