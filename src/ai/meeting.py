"""Meeting intelligence — extract action items, decisions, and people from meeting notes."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.meeting")

EXTRACTION_PROMPT = """Analyze this meeting note and extract structured information. Return a JSON object with:
{
  "action_items": [
    {"text": "description", "assignee": "person name or null", "due_date": "YYYY-MM-DD or null"}
  ],
  "decisions": ["decision 1", "decision 2"],
  "people": [
    {"name": "Person Name", "role": "their role if mentioned or null"}
  ]
}

Return ONLY the JSON object, no explanation."""


async def extract_meeting_data(note_id: str) -> dict:
    """Extract action items, decisions, and people from a meeting-type note.

    Returns dict with counts of extracted items.
    """
    cfg = get_config()
    if not cfg.features.meeting_intelligence:
        return {"status": "disabled"}

    db = await get_db()

    # Fetch note
    rows = await db.execute_fetchall(
        "SELECT title, content, type FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not rows:
        return {"status": "note_not_found"}

    # Only process meeting-type notes
    if rows[0]["type"] != "meeting":
        return {"status": "not_meeting"}

    content = rows[0]["content"]
    title = rows[0]["title"]

    if not content.strip():
        return {"status": "empty_content"}

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": EXTRACTION_PROMPT},
                {"role": "user", "content": f"Meeting: {title}\n\n{content}"},
            ],
            "temperature": 0.2,
            "max_tokens": 1000,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()

        # Parse JSON — handle markdown code blocks
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()
        data = json.loads(raw)

    except Exception as e:
        logger.warning("Meeting extraction LLM call failed for note %s: %s", note_id, e)
        return {"status": "llm_error", "error": str(e)}

    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    action_count = 0
    people_count = 0

    # Store action items
    for item in data.get("action_items", []):
        if not item.get("text"):
            continue
        action_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO action_items (id, note_id, text, assignee, due_date, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'todo', ?)""",
            (action_id, note_id, item["text"], item.get("assignee"), item.get("due_date"), now),
        )
        action_count += 1

    # Store people
    for person in data.get("people", []):
        if not person.get("name"):
            continue
        # Check if person already exists
        existing = await db.execute_fetchall("SELECT id FROM people WHERE name = ?", (person["name"],))
        if existing:
            person_id = existing[0]["id"]
        else:
            person_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO people (id, name, role, created_at) VALUES (?, ?, ?, ?)",
                (person_id, person["name"], person.get("role"), now),
            )

        # Link person to note
        await db.execute(
            "INSERT OR IGNORE INTO note_people (note_id, person_id) VALUES (?, ?)",
            (note_id, person_id),
        )
        people_count += 1

    await db.commit()
    logger.info(
        "Meeting extraction for note %s: %d actions, %d people",
        note_id,
        action_count,
        people_count,
    )

    return {
        "status": "ok",
        "action_items": action_count,
        "people": people_count,
        "decisions": len(data.get("decisions", [])),
    }
