"""Entity extraction — extract people, projects, decisions, technologies from notes.

Uses LLM to extract named entities and stores them in a knowledge graph
alongside note connections. Entities persist across notes, building
a growing ontology of the user's world.
"""

from __future__ import annotations

import contextlib
import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.entities")

ENTITY_TYPES = ["person", "project", "technology", "decision", "team", "metric", "concept"]

EXTRACT_PROMPT = """Extract named entities from this note. Return JSON only.

Categories: person, project, technology, decision, team, metric, concept

Rules:
- person: Names of people (e.g. "Sofia", "Alex Chen")
- project: Named projects/initiatives (e.g. "IDP", "Terraform Migration")
- technology: Tech/tools/frameworks (e.g. "SQLite", "Kubernetes", "ONNX")
- decision: Key decisions made (e.g. "Switch to weekly on-call rotation")
- team: Team names (e.g. "Platform Engineering", "SRE")
- metric: Named metrics (e.g. "MTTR", "deployment frequency", "DORA")
- concept: Abstract ideas/patterns (e.g. "stream-aligned teams", "golden path")

Return format:
{"entities": [{"name": "Sofia", "type": "person", "context": "flagged on-call fatigue"}]}

Only extract entities actually mentioned. Be precise. Max 15 entities.

Note title: {title}
Note content:
{content}"""


async def extract_entities(note_id: str) -> list[dict]:
    """Extract entities from a note using LLM.

    Returns list of dicts: [{name, type, context, note_id}]
    """
    cfg = get_config()
    db = await get_db()

    # Fetch note
    rows = await db.execute_fetchall(
        "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not rows:
        return []

    title = rows[0]["title"]
    content = (rows[0]["content"] or "")[:3000]  # Limit for LLM context

    prompt = EXTRACT_PROMPT.replace("{title}", title).replace("{content}", content)

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "You extract structured entities from text. Return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 800,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()

        # Parse JSON — handle markdown code blocks
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        data = json.loads(raw)
        entities = data.get("entities", [])

    except Exception as e:
        logger.warning("Entity extraction failed for note %s: %s", note_id, e)
        # Fallback: basic heuristic extraction
        entities = _heuristic_extract(title, content)

    # Store entities
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    stored = []

    for ent in entities[:15]:
        name = ent.get("name", "").strip()
        etype = ent.get("type", "concept").lower()
        context = ent.get("context", "")

        if not name or etype not in ENTITY_TYPES:
            continue

        # Upsert entity (deduplicate by normalized name + type)
        normalized = name.lower().strip()
        existing = await db.execute_fetchall(
            "SELECT id FROM entities WHERE normalized_name = ? AND type = ?",
            (normalized, etype),
        )

        if existing:
            entity_id = existing[0]["id"]
            # Update last_seen
            await db.execute(
                "UPDATE entities SET mention_count = mention_count + 1, last_seen = ? WHERE id = ?",
                (now, entity_id),
            )
        else:
            entity_id = str(uuid.uuid4())
            await db.execute(
                """INSERT INTO entities (id, name, normalized_name, type, first_seen, last_seen, mention_count)
                   VALUES (?, ?, ?, ?, ?, ?, 1)""",
                (entity_id, name, normalized, etype, now, now),
            )
            try:
                from src.ai.entity_resolution import resolve_new_entity

                entity_id = await resolve_new_entity(entity_id, name, etype, context)
            except Exception as e:
                logger.debug("Entity resolution skipped: %s", e)

        # Link entity to note
        with contextlib.suppress(Exception):
            await db.execute(
                """INSERT OR IGNORE INTO entity_mentions
                   (entity_id, note_id, context, created_at)
                   VALUES (?, ?, ?, ?)""",
                (entity_id, note_id, context[:200], now),
            )

        stored.append(
            {
                "id": entity_id,
                "name": name,
                "type": etype,
                "context": context,
            }
        )

    await db.commit()
    logger.info("Extracted %d entities from note %s", len(stored), note_id)
    return stored


def _heuristic_extract(title: str, content: str) -> list[dict]:
    """Basic heuristic entity extraction when LLM is unavailable."""
    import re

    entities = []

    text = f"{title} {content}"

    # Find capitalized multi-word names (likely people/projects)
    names = re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b", text)
    seen = set()
    for name in names[:5]:
        if name.lower() not in seen:
            seen.add(name.lower())
            entities.append({"name": name, "type": "person", "context": ""})

    # Find common tech terms
    tech_patterns = [
        r"\b(Kubernetes|Docker|PostgreSQL|SQLite|Redis|Kafka|Terraform|AWS|GCP|Python|Node\.js|ONNX)\b",
        r"\b(React|FastAPI|GraphQL|gRPC|REST|YAML|JSON|CI/CD|GitLab|GitHub)\b",
    ]
    for pattern in tech_patterns:
        for match in re.findall(pattern, text, re.IGNORECASE)[:3]:
            if match.lower() not in seen:
                seen.add(match.lower())
                entities.append({"name": match, "type": "technology", "context": ""})

    # Find metrics
    metrics = re.findall(r"\b(MTTR|MTTD|DORA|SLA|SLO|SLI|P[0-3]|OKR)\b", text)
    for m in set(metrics):
        if m.lower() not in seen:
            seen.add(m.lower())
            entities.append({"name": m, "type": "metric", "context": ""})

    return entities


async def get_entity(entity_id: str) -> dict | None:
    """Get entity with all its note mentions."""
    db = await get_db()

    rows = await db.execute_fetchall(
        "SELECT * FROM entities WHERE id = ?",
        (entity_id,),
    )
    if not rows:
        return None

    entity = dict(rows[0])

    # Get mentions
    mentions = await db.execute_fetchall(
        """SELECT em.context, em.created_at, n.id as note_id, n.title
           FROM entity_mentions em
           JOIN notes n ON n.id = em.note_id
           WHERE em.entity_id = ? AND n.deleted_at IS NULL
           ORDER BY em.created_at DESC""",
        (entity_id,),
    )
    entity["mentions"] = [dict(m) for m in mentions]

    # Get related entities (co-mentioned in same notes)
    related = await db.execute_fetchall(
        """SELECT DISTINCT e2.id, e2.name, e2.type, COUNT(*) as co_mentions
           FROM entity_mentions em1
           JOIN entity_mentions em2 ON em1.note_id = em2.note_id
           JOIN entities e2 ON e2.id = em2.entity_id
           WHERE em1.entity_id = ? AND em2.entity_id != ?
           GROUP BY e2.id
           ORDER BY co_mentions DESC
           LIMIT 10""",
        (entity_id, entity_id),
    )
    entity["related_entities"] = [dict(r) for r in related]

    return entity


async def list_entities(
    entity_type: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """List all entities, optionally filtered by type."""
    db = await get_db()

    if entity_type:
        rows = await db.execute_fetchall(
            """SELECT * FROM entities WHERE type = ?
               ORDER BY mention_count DESC, last_seen DESC LIMIT ?""",
            (entity_type, limit),
        )
    else:
        rows = await db.execute_fetchall(
            """SELECT * FROM entities
               ORDER BY mention_count DESC, last_seen DESC LIMIT ?""",
            (limit,),
        )

    return [dict(r) for r in rows]


async def entity_search(query: str, limit: int = 10) -> list[dict]:
    """Search entities by name."""
    db = await get_db()
    rows = await db.execute_fetchall(
        """SELECT * FROM entities
           WHERE normalized_name LIKE ?
           ORDER BY mention_count DESC LIMIT ?""",
        (f"%{query.lower()}%", limit),
    )
    return [dict(r) for r in rows]
