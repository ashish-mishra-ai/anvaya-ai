"""Learning Path Generation — analyze notes and recommend what to learn next."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.learning")


async def generate_learning_path(topic: str | None = None, tag: str | None = None) -> dict:
    """Generate a learning path based on the user's notes.

    Steps:
    1. Find all objects related to the topic/tag (semantic search + tag filter)
    2. Analyze what concepts the user has written about
    3. Send to LLM for analysis of mastery, gaps, and recommended path
    4. Return structured learning path

    Args:
        topic: Optional topic string to search for.
        tag: Optional tag name to filter by.

    Returns:
        Dict with topic, mastered, intermediate, gaps, missing,
        recommended_path, source_count, and generated_at.
    """
    cfg = get_config()
    db = await get_db()

    related_objects: list[dict] = []

    # Strategy 1: Filter by tag if provided
    if tag:
        rows = await db.execute_fetchall(
            """SELECT o.id, o.type, o.title, o.content, o.created_at
               FROM objects o
               JOIN object_tags ot ON o.id = ot.object_id
               JOIN tags t ON ot.tag_id = t.id
               WHERE t.name = ? AND o.deleted_at IS NULL
               ORDER BY o.created_at DESC
               LIMIT 50""",
            (tag,),
        )
        related_objects.extend([dict(r) for r in rows])

        # Also check notes table with note_tags
        if len(related_objects) < 5:
            rows = await db.execute_fetchall(
                """SELECT n.id, n.type, n.title, n.content, n.created_at
                   FROM notes n
                   JOIN note_tags nt ON n.id = nt.note_id
                   JOIN tags t ON nt.tag_id = t.id
                   WHERE t.name = ? AND n.deleted_at IS NULL
                   ORDER BY n.created_at DESC
                   LIMIT 50""",
                (tag,),
            )
            existing_ids = {o["id"] for o in related_objects}
            for r in rows:
                if r["id"] not in existing_ids:
                    related_objects.append(dict(r))

    # Strategy 2: Semantic search by topic if provided
    if topic:
        try:
            from src.api.search import semantic_search, keyword_search
            from src.utils.vectors import reciprocal_rank_fusion

            sem_results = await semantic_search(topic, limit=30)
            kw_results = await keyword_search(topic, limit=30)
            kw_ranked = [(nid, score) for nid, score, _ in kw_results]
            fused = reciprocal_rank_fusion(kw_ranked, sem_results)

            existing_ids = {o["id"] for o in related_objects}
            for nid, _score in fused[:30]:
                if nid in existing_ids:
                    continue
                # Try objects table first
                rows = await db.execute_fetchall(
                    "SELECT id, type, title, content, created_at FROM objects WHERE id = ? AND deleted_at IS NULL",
                    (nid,),
                )
                if not rows:
                    rows = await db.execute_fetchall(
                        "SELECT id, type, title, content, created_at FROM notes WHERE id = ? AND deleted_at IS NULL",
                        (nid,),
                    )
                if rows:
                    related_objects.append(dict(rows[0]))
                    existing_ids.add(nid)
        except Exception as e:
            logger.warning("Search failed during learning path generation: %s", e)

    # Strategy 3: If neither tag nor topic, get recent objects
    if not related_objects:
        rows = await db.execute_fetchall(
            """SELECT id, type, title, content, created_at
               FROM objects
               WHERE deleted_at IS NULL AND content != ''
               ORDER BY created_at DESC
               LIMIT 50"""
        )
        related_objects.extend([dict(r) for r in rows])

        if len(related_objects) < 5:
            existing_ids = {o["id"] for o in related_objects}
            rows = await db.execute_fetchall(
                """SELECT id, type, title, content, created_at
                   FROM notes
                   WHERE deleted_at IS NULL AND content != ''
                   ORDER BY created_at DESC
                   LIMIT 50"""
            )
            for r in rows:
                if r["id"] not in existing_ids:
                    related_objects.append(dict(r))

    if not related_objects:
        return {
            "topic": topic or tag or "general",
            "mastered": [],
            "intermediate": [],
            "gaps": [],
            "missing": [],
            "recommended_path": [],
            "source_count": 0,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "message": "No notes found to analyze. Start writing about this topic to generate a learning path.",
        }

    # Build context for LLM
    topic_label = topic or tag or "your knowledge base"
    notes_context = []
    for obj in related_objects[:30]:  # Limit to keep prompt manageable
        content_preview = (obj["content"] or "")[:800]
        notes_context.append(
            f"- [{obj['type']}] \"{obj['title']}\" ({obj['created_at']})\n  {content_preview}"
        )
    notes_text = "\n\n".join(notes_context)

    system_prompt = (
        "You are Anvaya, a personal knowledge assistant specializing in learning analysis. "
        "Analyze the user's notes and provide a structured learning path assessment. "
        "Be specific — reference actual note titles and content when categorizing. "
        "Return your analysis in this exact structure with clear sections."
    )

    user_prompt = f"""Based on these {len(related_objects)} notes about "{topic_label}", analyze the user's knowledge:

{notes_text}

Provide a structured analysis:

## Mastered
Concepts the user understands well (many detailed notes, clear explanations). List each with brief evidence.

## Intermediate
Concepts mentioned with some depth but not fully explored. List each with what's missing.

## Gaps
Concepts briefly mentioned but lacking depth. List each with what the user should learn.

## Missing
Important related concepts not covered at all. List each with why it matters.

## Recommended Learning Path
An ordered list of 5-10 topics to study next, from most to least important. For each:
- Topic name
- Why it's important
- Suggested starting point or resource type

Be concise but specific. Reference actual note titles where relevant."""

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
            "max_tokens": 2000,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        analysis = response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Learning path generation failed: %s", e)
        raise RuntimeError(f"Learning path generation failed: {e}") from e

    # Parse the LLM output into structured sections
    sections = _parse_learning_sections(analysis)

    return {
        "topic": topic_label,
        "mastered": sections.get("mastered", []),
        "intermediate": sections.get("intermediate", []),
        "gaps": sections.get("gaps", []),
        "missing": sections.get("missing", []),
        "recommended_path": sections.get("recommended_path", []),
        "raw_analysis": analysis,
        "source_count": len(related_objects),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }


def _parse_learning_sections(text: str) -> dict:
    """Parse LLM learning analysis into structured sections.

    Best-effort parsing: extracts bullet points under each heading.
    Falls back to raw text if structure is unclear.
    """
    sections: dict[str, list[str]] = {
        "mastered": [],
        "intermediate": [],
        "gaps": [],
        "missing": [],
        "recommended_path": [],
    }

    # Map heading variants to section keys
    heading_map = {
        "mastered": "mastered",
        "intermediate": "intermediate",
        "gaps": "gaps",
        "missing": "missing",
        "recommended learning path": "recommended_path",
        "recommended path": "recommended_path",
        "learning path": "recommended_path",
    }

    current_section: str | None = None
    for line in text.split("\n"):
        stripped = line.strip()

        # Check if this is a section heading (## Heading or **Heading**)
        heading_text = ""
        if stripped.startswith("##"):
            heading_text = stripped.lstrip("#").strip().lower()
        elif stripped.startswith("**") and stripped.endswith("**"):
            heading_text = stripped.strip("*").strip().lower()

        if heading_text:
            for key, section_name in heading_map.items():
                if key in heading_text:
                    current_section = section_name
                    break
            continue

        # Collect bullet points under current section
        if current_section and stripped and (stripped.startswith("-") or stripped.startswith("*") or stripped[0:1].isdigit()):
            # Clean up the bullet
            item = stripped.lstrip("-*").strip()
            if item and item[0:1].isdigit():
                # Remove numbering like "1. " or "1) "
                parts = item.split(".", 1) if "." in item[:3] else item.split(")", 1) if ")" in item[:3] else [item]
                item = parts[-1].strip() if len(parts) > 1 else item
            if item:
                sections[current_section].append(item)

    return sections
