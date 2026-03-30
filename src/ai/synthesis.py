"""Digest and summary generation."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.synthesis")


async def weekly_digest(date_from: str, date_to: str) -> dict:
    """Generate a weekly digest for the given period.

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).

    Returns:
        Dict with digest fields suitable for SynthesizeResponse.
    """
    cfg = get_config()
    db = await get_db()

    # Fetch notes in the period
    rows = await db.execute_fetchall(
        """SELECT id, title, content, type, created_at
           FROM notes
           WHERE deleted_at IS NULL AND date(created_at) >= ? AND date(created_at) <= ?
           ORDER BY created_at""",
        (date_from, date_to),
    )

    if not rows:
        # No notes — return a simple message
        digest_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return {
            "id": digest_id,
            "title": f"Weekly Digest: {date_from} to {date_to}",
            "content": "No notes were created during this period.",
            "period_start": date_from,
            "period_end": date_to,
            "created_at": now,
        }

    # Fetch action items in the period
    action_rows = await db.execute_fetchall(
        """SELECT a.text, a.status, a.assignee, n.title as note_title
           FROM action_items a
           LEFT JOIN notes n ON a.note_id = n.id
           WHERE a.created_at >= ? AND a.created_at <= ?""",
        (date_from, date_to + " 23:59:59"),
    )

    # Build context for LLM
    notes_summary = []
    for r in rows:
        content_preview = r["content"][:500] if r["content"] else ""
        notes_summary.append(
            f"- [{r['type']}] {r['title']} ({r['created_at']})\n  {content_preview}"
        )
    notes_text = "\n".join(notes_summary)

    actions_text = ""
    if action_rows:
        actions_text = "\n\nAction Items:\n" + "\n".join(
            f"- [{r['status']}] {r['text']} (from: {r['note_title'] or 'unknown'})"
            for r in action_rows
        )

    prompt = f"""Synthesize these notes from {date_from} to {date_to} into a weekly digest.

Notes ({len(rows)} total):
{notes_text}
{actions_text}

Create a digest with:
1. **Key Themes** — main topics and patterns across notes
2. **Action Items Summary** — status of action items, what's pending
3. **Insights** — connections or patterns you notice
4. **Week Ahead** — suggestions based on what was discussed

Format with markdown headers. Be concise but insightful."""

    try:
        from litellm import acompletion

        model = f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {"model": model, "messages": [
            {"role": "system", "content": "You are Anvaya, a personal knowledge assistant. Generate clear, useful weekly digests."},
            {"role": "user", "content": prompt},
        ], "temperature": 0.5, "max_tokens": 2000}

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        digest_content = response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Digest generation failed: %s", e)
        raise RuntimeError(f"Digest generation failed: {e}") from e

    # Store digest
    digest_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    title = f"Weekly Digest: {date_from} to {date_to}"

    await db.execute(
        """INSERT INTO digests (id, type, title, content, period_start, period_end, created_at)
           VALUES (?, 'weekly', ?, ?, ?, ?, ?)""",
        (digest_id, title, digest_content, date_from, date_to, now),
    )
    await db.commit()

    logger.info("Generated weekly digest %s for %s to %s", digest_id, date_from, date_to)

    return {
        "id": digest_id,
        "title": title,
        "content": digest_content,
        "period_start": date_from,
        "period_end": date_to,
        "created_at": now,
    }
