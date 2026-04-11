"""Entity resolution — LLM-assisted deduplication of near-duplicate graph nodes."""

from __future__ import annotations

import json
import logging
from difflib import SequenceMatcher
from typing import Any

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.entity_resolution")


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


async def _llm_same_entity(name_a: str, name_b: str, etype: str, ctx_a: str, ctx_b: str) -> bool:
    cfg = get_config()
    if not cfg.features.entity_resolution_llm:
        return False
    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        prompt = f"""Are these two mentions the same real-world {etype}?
A: "{name_a}" (context: {ctx_a[:200]})
B: "{name_b}" (context: {ctx_b[:200]})
Answer JSON only: {{"same": true or false}}"""
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You decide entity coreference. JSON only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.0,
            "max_tokens": 80,
        }
        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw.strip())
        return bool(data.get("same"))
    except Exception as e:
        logger.debug("LLM entity merge skipped: %s", e)
        return False


async def merge_entities_into(canonical_id: str, duplicate_id: str) -> None:
    """Re-point mentions and remove duplicate entity row."""
    db = await get_db()
    overlap = await db.execute_fetchall(
        """SELECT em.note_id FROM entity_mentions em
           INNER JOIN entity_mentions em2
             ON em.note_id = em2.note_id AND em2.entity_id = ?
           WHERE em.entity_id = ?""",
        (canonical_id, duplicate_id),
    )
    for row in overlap:
        await db.execute(
            "DELETE FROM entity_mentions WHERE entity_id = ? AND note_id = ?",
            (duplicate_id, row["note_id"]),
        )
    await db.execute(
        "UPDATE entity_mentions SET entity_id = ? WHERE entity_id = ?",
        (canonical_id, duplicate_id),
    )
    dup_mc = await db.execute_fetchall("SELECT mention_count FROM entities WHERE id = ?", (duplicate_id,))
    extra = int(dup_mc[0]["mention_count"]) if dup_mc else 0
    await db.execute(
        "UPDATE entities SET mention_count = mention_count + ? WHERE id = ?",
        (extra, canonical_id),
    )
    await db.execute("DELETE FROM entities WHERE id = ?", (duplicate_id,))
    await db.commit()
    logger.info("Merged entity %s into %s", duplicate_id, canonical_id)


async def resolve_new_entity(entity_id: str, name: str, etype: str, context: str) -> str:
    """If a near-duplicate exists, merge into it and return canonical id."""
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT id, name, normalized_name FROM entities
           WHERE type = ? AND id != ?""",
        (etype, entity_id),
    )
    candidates: list[tuple[str, str, str]] = []
    for r in rows:
        oid, oname, onorm = r["id"], r["name"], r["normalized_name"]
        if _similarity(name, oname) >= 0.55 or _similarity(name, onorm) >= 0.55:
            candidates.append((oid, oname, onorm))

    if not candidates:
        return entity_id

    for oid, oname, _ in candidates[:8]:
        ctx_rows = await db.execute_fetchall(
            "SELECT context FROM entity_mentions WHERE entity_id = ? LIMIT 1",
            (oid,),
        )
        ctx_b = ctx_rows[0]["context"] if ctx_rows else ""
        if await _llm_same_entity(name, oname, etype, context, ctx_b):
            # Merge new entity into older canonical oid
            await merge_entities_into(oid, entity_id)
            return oid

    return entity_id
