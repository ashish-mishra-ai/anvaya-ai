"""Communication Style Learning — learn and replicate the user's writing style."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.style")

VALID_CONTEXTS = {"email", "meeting_summary", "status_update", "decision", "general"}
MAX_SAMPLES = 50


async def _ensure_table() -> None:
    """Ensure the style_samples table exists (idempotent)."""
    db = await get_db()
    await db.execute("""
        CREATE TABLE IF NOT EXISTS style_samples (
            id TEXT PRIMARY KEY,
            context TEXT,
            sample_text TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    await db.commit()


async def _enforce_max_samples() -> None:
    """Delete oldest samples if count exceeds MAX_SAMPLES."""
    db = await get_db()
    rows = await db.execute_fetchall(
        "SELECT COUNT(*) as cnt FROM style_samples"
    )
    count = rows[0]["cnt"]
    if count > MAX_SAMPLES:
        excess = count - MAX_SAMPLES
        await db.execute(
            """DELETE FROM style_samples WHERE id IN (
                SELECT id FROM style_samples ORDER BY created_at ASC LIMIT ?
            )""",
            (excess,),
        )
        await db.commit()
        logger.info("Pruned %d oldest style samples (max %d)", excess, MAX_SAMPLES)


async def add_style_sample(context: str, sample_text: str) -> str:
    """Store a sample of the user's writing for style learning.

    Args:
        context: One of 'email', 'meeting_summary', 'status_update', 'decision', 'general'.
        sample_text: Example of the user's writing.

    Returns:
        The ID of the created sample.
    """
    await _ensure_table()
    db = await get_db()

    if context not in VALID_CONTEXTS:
        context = "general"

    sample_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        "INSERT INTO style_samples (id, context, sample_text, created_at) VALUES (?, ?, ?, ?)",
        (sample_id, context, sample_text, now),
    )
    await db.commit()

    # Enforce cap
    await _enforce_max_samples()

    logger.info("Added style sample %s (context=%s, %d chars)", sample_id, context, len(sample_text))
    return sample_id


async def get_style_samples(context: str | None = None, limit: int = 50) -> list[dict]:
    """Retrieve stored style samples, optionally filtered by context.

    Returns:
        List of dicts with id, context, sample_text, created_at.
    """
    await _ensure_table()
    db = await get_db()

    if context:
        rows = await db.execute_fetchall(
            "SELECT id, context, sample_text, created_at FROM style_samples WHERE context = ? ORDER BY created_at DESC LIMIT ?",
            (context, limit),
        )
    else:
        rows = await db.execute_fetchall(
            "SELECT id, context, sample_text, created_at FROM style_samples ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )

    return [dict(r) for r in rows]


async def delete_style_sample(sample_id: str) -> bool:
    """Delete a style sample by ID.

    Returns:
        True if deleted, False if not found.
    """
    await _ensure_table()
    db = await get_db()

    rows = await db.execute_fetchall(
        "SELECT id FROM style_samples WHERE id = ?", (sample_id,)
    )
    if not rows:
        return False

    await db.execute("DELETE FROM style_samples WHERE id = ?", (sample_id,))
    await db.commit()
    logger.info("Deleted style sample %s", sample_id)
    return True


async def generate_in_style(prompt: str, context: str = "general", max_tokens: int = 500) -> str:
    """Generate text matching the user's communication style.

    1. Fetch 3-5 most relevant style samples for this context
    2. Build a system prompt that includes the samples as style examples
    3. Call LLM with style-matching instructions
    4. Return generated text

    Args:
        prompt: What to write about.
        context: Style context — 'email', 'meeting_summary', 'status_update', 'decision', 'general'.
        max_tokens: Maximum tokens for the generated text.

    Returns:
        Generated text in the user's style.
    """
    cfg = get_config()
    await _ensure_table()
    db = await get_db()

    # Fetch samples: prefer matching context, fall back to any
    samples = await db.execute_fetchall(
        "SELECT sample_text, context FROM style_samples WHERE context = ? ORDER BY created_at DESC LIMIT 5",
        (context,),
    )

    if len(samples) < 3:
        # Supplement with samples from other contexts
        existing_ids_q = await db.execute_fetchall(
            "SELECT sample_text, context FROM style_samples ORDER BY created_at DESC LIMIT ?",
            (5,),
        )
        seen_texts = {s["sample_text"] for s in samples}
        for row in existing_ids_q:
            if row["sample_text"] not in seen_texts and len(samples) < 5:
                samples.append(row)
                seen_texts.add(row["sample_text"])

    # Build style examples block
    if samples:
        style_examples = "\n\n---\n\n".join(
            f"[Example — {s['context']}]\n{s['sample_text']}"
            for s in samples
        )
        style_instruction = (
            "The user has provided writing samples that reflect their personal style. "
            "Write in the same style as these examples. Match the tone, vocabulary, "
            "sentence structure, and level of detail.\n\n"
            f"## Writing Style Examples\n\n{style_examples}"
        )
    else:
        style_instruction = (
            "No writing style samples are available yet. "
            "Write in a clear, professional, and concise style."
        )

    system_prompt = (
        "You are Anvaya, a personal knowledge assistant. "
        "Your task is to generate text that sounds like the user wrote it.\n\n"
        f"{style_instruction}"
    )

    user_prompt = f"Write the following in my style (context: {context}):\n\n{prompt}"

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs: dict = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.7,
            "max_tokens": max_tokens,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Style generation failed: %s", e)
        raise RuntimeError(f"Style generation failed: {e}") from e


async def auto_collect_samples(object_id: str) -> None:
    """Automatically collect writing samples from user-created objects.

    When user writes a substantial note (>200 chars), extract the writing style:
    - If meeting type → save as 'meeting_summary' context
    - If decision type → save as 'decision' context
    - General notes → save as 'general' context
    Keep max 50 samples total (delete oldest when exceeded).

    Args:
        object_id: The ID of the object to potentially sample from.
    """
    db = await get_db()

    # Try objects table first, fall back to notes
    rows = await db.execute_fetchall(
        "SELECT id, type, title, content FROM objects WHERE id = ? AND deleted_at IS NULL",
        (object_id,),
    )
    if not rows:
        rows = await db.execute_fetchall(
            "SELECT id, type, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
            (object_id,),
        )
    if not rows:
        logger.debug("Object %s not found for auto style collection", object_id)
        return

    obj = rows[0]
    content = obj["content"] or ""

    # Only collect from substantial content
    if len(content) < 200:
        logger.debug("Object %s too short (%d chars) for style sampling", object_id, len(content))
        return

    # Determine context from object type
    obj_type = obj["type"] or "note"
    type_to_context = {
        "meeting": "meeting_summary",
        "decision": "decision",
        "email": "email",
        "status_update": "status_update",
    }
    context = type_to_context.get(obj_type, "general")

    # Use a reasonable excerpt (up to 1500 chars to capture style without storing too much)
    sample_text = content[:1500]

    await add_style_sample(context, sample_text)
    logger.info("Auto-collected style sample from object %s (type=%s, context=%s)", object_id, obj_type, context)
