"""Digest, summary, and instant synthesis generation."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.synthesis")

# Output format prompts for instant synthesis
SYNTHESIS_PROMPTS: dict[str, str] = {
    "summary": (
        "Synthesize these notes into a concise executive summary. "
        "Highlight consistent themes, contradictions, and gaps. "
        "Use clear headers and bullet points."
    ),
    "email": (
        "Write a professional email summarizing these notes. "
        "Use a clear, direct style. Include a subject line, greeting, "
        "body with key points, and a closing."
    ),
    "blog_post": (
        "Turn these notes into a blog post draft with an engaging introduction, "
        "key points organized into sections with headers, and a thoughtful conclusion. "
        "Make it readable and interesting."
    ),
    "decision_doc": (
        "Create a decision document based on these notes. Structure it as: "
        "Context (what problem are we solving), Options Considered (each with pros/cons), "
        "Recommended Decision (with reasoning), and Consequences (risks and next steps)."
    ),
    "presentation_outline": (
        "Create a slide deck outline based on these notes. Include: "
        "a title slide, 5-8 content slides (each with a title and 3-4 bullet points), "
        "and a closing/Q&A slide. Keep slides concise and visual-friendly."
    ),
    "action_plan": (
        "Extract all action items from these notes. Group them by priority "
        "(High/Medium/Low). For each action item, include: the action, "
        "who should own it (if mentioned), and a suggested timeline. "
        "Add a summary section at the top."
    ),
}

VALID_FORMATS = set(SYNTHESIS_PROMPTS.keys())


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

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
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


async def instant_synthesis(object_ids: list[str], output_format: str = "summary") -> dict:
    """Synthesize multiple objects into a structured output.

    Args:
        object_ids: List of 2-20 object IDs to synthesize.
        output_format: One of 'summary', 'email', 'blog_post', 'decision_doc',
                       'presentation_outline', 'action_plan'.

    Returns:
        Dict with title, content, format, source_count, source_ids.
    """
    cfg = get_config()
    db = await get_db()

    if output_format not in VALID_FORMATS:
        output_format = "summary"

    if len(object_ids) < 1:
        raise ValueError("At least 1 object ID is required")
    if len(object_ids) > 20:
        raise ValueError("Maximum 20 object IDs allowed")

    # Fetch all specified objects (try objects table first, then notes)
    fetched_objects: list[dict] = []
    for oid in object_ids:
        rows = await db.execute_fetchall(
            "SELECT id, type, title, content, created_at FROM objects WHERE id = ? AND deleted_at IS NULL",
            (oid,),
        )
        if not rows:
            rows = await db.execute_fetchall(
                "SELECT id, type, title, content, created_at FROM notes WHERE id = ? AND deleted_at IS NULL",
                (oid,),
            )
        if rows:
            fetched_objects.append(dict(rows[0]))

    if not fetched_objects:
        return {
            "title": f"Synthesis ({output_format})",
            "content": "None of the specified objects were found.",
            "format": output_format,
            "source_count": 0,
            "source_ids": [],
        }

    # Build context block with all content
    context_parts = []
    for obj in fetched_objects:
        content = (obj["content"] or "")[:2000]  # Limit per-object to keep prompt manageable
        context_parts.append(
            f"### [{obj['type']}] {obj['title']}\n"
            f"*Created: {obj['created_at']}*\n\n{content}"
        )
    context_block = "\n\n---\n\n".join(context_parts)

    # Check if communication style samples exist for tone matching
    style_instruction = ""
    try:
        style_rows = await db.execute_fetchall(
            "SELECT sample_text, context FROM style_samples ORDER BY created_at DESC LIMIT 3"
        )
        if style_rows:
            examples = "\n\n".join(
                f"[Style example — {s['context']}]: {s['sample_text'][:500]}"
                for s in style_rows
            )
            style_instruction = (
                "\n\nIMPORTANT: Match the user's writing style based on these examples. "
                "Use similar tone, vocabulary, and sentence structure:\n\n"
                f"{examples}"
            )
    except Exception:
        pass  # style_samples table might not exist yet — that's fine

    format_prompt = SYNTHESIS_PROMPTS[output_format]

    system_prompt = (
        "You are Anvaya, a personal knowledge assistant. "
        "You produce high-quality synthesized outputs from the user's notes."
        f"{style_instruction}"
    )

    user_prompt = (
        f"{format_prompt}\n\n"
        f"Source material ({len(fetched_objects)} notes/objects):\n\n"
        f"{context_block}"
    )

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs: dict = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.5,
            "max_tokens": 2500,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        content = response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Instant synthesis failed: %s", e)
        raise RuntimeError(f"Instant synthesis failed: {e}") from e

    # Generate a title from the first line or a default
    title_candidates = [obj["title"] for obj in fetched_objects[:3]]
    title = f"Synthesis: {', '.join(title_candidates)}"
    if len(title) > 100:
        title = title[:97] + "..."

    logger.info(
        "Generated instant synthesis (%s) from %d objects",
        output_format, len(fetched_objects),
    )

    return {
        "title": title,
        "content": content,
        "format": output_format,
        "source_count": len(fetched_objects),
        "source_ids": [obj["id"] for obj in fetched_objects],
    }
