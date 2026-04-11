"""Smart Triage — auto-categorize incoming objects using LLM."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.triage")

TRIAGE_PROMPT = """You are a smart triage assistant. Given the following note/object, categorize it into exactly one category:

- ACT: Needs immediate action (contains tasks, deadlines, requests, commitments)
- READ: Worth reading soon but not actionable right now (articles, insights, reference material)
- FILE: Store for future reference (documentation, stable info, records)
- IGNORE: Noise, irrelevant, or already handled

Also, if the category is ACT, extract specific action items as a list.

Respond ONLY with a JSON object in this exact format:
{
    "category": "ACT|READ|FILE|IGNORE",
    "reasoning": "Brief explanation of why this category",
    "action_items": ["action item 1", "action item 2"]
}

The action_items array should be empty unless category is ACT."""


async def triage_object(object_id: str) -> dict:
    """Categorize an object using LLM triage.

    Returns dict with keys: triage_status, action_items, reasoning.
    """
    cfg = get_config()
    db = await get_db()

    # Fetch the object
    rows = await db.execute_fetchall(
        "SELECT id, type, title, content FROM objects WHERE id = ? AND deleted_at IS NULL",
        (object_id,),
    )
    if not rows:
        logger.warning("Triage: object %s not found", object_id)
        return {"triage_status": None, "action_items": [], "reasoning": "Object not found"}

    obj = rows[0]
    title = obj["title"]
    content = (obj["content"] or "")[:2000]  # Limit context size
    obj_type = obj["type"]

    # Build LLM request
    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": TRIAGE_PROMPT},
                {
                    "role": "user",
                    "content": f"Type: {obj_type}\nTitle: {title}\n\nContent:\n{content}",
                },
            ],
            "temperature": 0.3,
            "max_tokens": 500,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()

        # Parse JSON response — handle markdown code blocks
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        result = json.loads(raw)
        category = result.get("category", "FILE").upper()
        reasoning = result.get("reasoning", "")
        action_items_text = result.get("action_items", [])

        # Validate category
        valid_categories = {"ACT", "READ", "FILE", "IGNORE"}
        if category not in valid_categories:
            category = "FILE"

        triage_status = category.lower()

    except Exception as e:
        logger.warning("Triage LLM call failed for object %s: %s", object_id, e)
        return {"triage_status": "file", "action_items": [], "reasoning": f"LLM error: {e}"}

    # Store triage status on the object
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "UPDATE objects SET triage_status = ?, updated_at = ? WHERE id = ?",
        (triage_status, now, object_id),
    )

    # Auto-create action items for ACT category
    created_action_items = []
    if triage_status == "act" and action_items_text:
        for item_text in action_items_text[:10]:  # Limit to 10 action items
            if not isinstance(item_text, str) or not item_text.strip():
                continue
            action_id = str(uuid.uuid4())
            await db.execute(
                """INSERT INTO action_items (id, note_id, text, status, created_at)
                   VALUES (?, ?, ?, 'todo', ?)""",
                (action_id, object_id, item_text.strip(), now),
            )
            created_action_items.append(item_text.strip())

    await db.commit()
    logger.info(
        "Triaged object %s as %s (%d action items)",
        object_id,
        triage_status,
        len(created_action_items),
    )

    return {
        "triage_status": triage_status,
        "action_items": created_action_items,
        "reasoning": reasoning,
    }
