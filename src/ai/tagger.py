"""Auto-tagging — suggest tags for notes using LLM."""

from __future__ import annotations

import json
import logging
import uuid

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.tagger")


async def auto_tag(note_id: str) -> list[str]:
    """Auto-tag a note using LLM.

    Sends note title + first 500 chars of content to the configured LLM
    and asks for 1-5 tag suggestions. Creates tags if they don't exist and
    links them to the note with source='ai'.

    Returns list of tag names applied.
    """
    cfg = get_config()
    if not cfg.features.auto_tag:
        return []

    db = await get_db()

    # Fetch note
    rows = await db.execute_fetchall(
        "SELECT title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not rows:
        return []

    title = rows[0]["title"]
    content = rows[0]["content"][:500]

    # Build LLM request
    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": 'You are a note tagging assistant. Suggest 1-5 concise, relevant tags for the given note. Return ONLY a JSON array of tag strings, e.g. ["tag1", "tag2"]. No explanation.',
                },
                {
                    "role": "user",
                    "content": f"Title: {title}\n\nContent: {content}",
                },
            ],
            "temperature": 0.3,
            "max_tokens": 200,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()

        # Parse JSON array — handle possible markdown code blocks
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        tag_names: list[str] = json.loads(raw)
        if not isinstance(tag_names, list):
            logger.warning("LLM returned non-list for tags: %s", raw)
            return []

        # Limit to 5 tags, clean up
        tag_names = [t.strip().lower() for t in tag_names if isinstance(t, str) and t.strip()][:5]

    except Exception as e:
        logger.warning("Auto-tag LLM call failed for note %s: %s", note_id, e)
        return []

    # Remove existing AI tags for this note
    await db.execute("DELETE FROM note_tags WHERE note_id = ? AND source = 'ai'", (note_id,))

    # Create/link tags
    applied = []
    for name in tag_names:
        # Get or create tag
        existing = await db.execute_fetchall("SELECT id FROM tags WHERE name = ?", (name,))
        if existing:
            tag_id = existing[0]["id"]
        else:
            tag_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO tags (id, name, is_auto) VALUES (?, ?, 1)",
                (tag_id, name),
            )

        await db.execute(
            "INSERT OR IGNORE INTO note_tags (note_id, tag_id, source, confidence) VALUES (?, ?, 'ai', 0.8)",
            (note_id, tag_id),
        )
        applied.append(name)

    await db.commit()
    logger.info("Auto-tagged note %s with %d tags: %s", note_id, len(applied), applied)
    return applied
