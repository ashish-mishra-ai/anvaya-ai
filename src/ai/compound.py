"""Compounding intelligence — chat answers become indexed knowledge.

Implements the "compound" step from the Graphify/Karpathy workflow:
1. After a chat answer is generated, evaluate if it contains synthesis worth keeping
2. If yes, store it as an "insight" note with source attribution
3. Index it (embeddings + connections + entities) so future queries benefit
4. Every interaction genuinely makes the knowledge graph smarter
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

logger = logging.getLogger("anvaya.ai.compound")

# Minimum quality bar for compounding
MIN_SOURCES = 2  # Must reference at least 2 source notes
MIN_ANSWER_LENGTH = 200  # Must be substantive (not a one-liner)
MIN_GRAPH_HOPS = 1  # Must have used graph traversal (cross-cutting insight)

# Prompts that indicate synthesis (not just lookup)
SYNTHESIS_INDICATORS = [
    "why",
    "how",
    "relationship between",
    "connection between",
    "compare",
    "contrast",
    "summarize",
    "implications",
    "what changed",
    "pattern",
    "trend",
    "impact",
    "correlat",
    "because",
    "led to",
    "caused",
]


def should_compound(
    question: str,
    answer: str,
    sources: list,
    graph_hops: int,
) -> bool:
    """Decide if a chat answer is worth compounding into the knowledge graph.

    We compound when:
    1. The answer drew from multiple notes (cross-cutting)
    2. The answer is substantive (not a one-liner)
    3. The question asked for synthesis (not just lookup)
    4. Graph traversal was used (found non-obvious connections)
    """
    # Basic length check
    if len(answer) < MIN_ANSWER_LENGTH:
        return False

    # Must reference multiple sources
    if len(sources) < MIN_SOURCES:
        return False

    # Prefer answers that used graph traversal
    if graph_hops < MIN_GRAPH_HOPS:
        # Still allow if the question is clearly asking for synthesis
        question_lower = question.lower()
        is_synthesis_q = any(ind in question_lower for ind in SYNTHESIS_INDICATORS)
        if not is_synthesis_q:
            return False

    return True


async def compound_answer(
    question: str,
    answer: str,
    sources: list,
    graph_hops: int,
) -> dict | None:
    """Store a chat answer as a compounded insight note.

    Returns the created note dict, or None if compounding was skipped.
    """
    if not should_compound(question, answer, sources, graph_hops):
        logger.debug("Skipping compounding: quality bar not met")
        return None

    from src.database import get_db

    db = await get_db()
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    note_id = str(uuid.uuid4())

    # Build title from question (truncate cleanly)
    title = f"Insight: {question[:80]}"
    if len(question) > 80:
        title = title[: title.rfind(" ")] + "…" if " " in title[70:] else title[:80] + "…"

    # Build content with source attribution
    [s.title for s in sources if hasattr(s, "title")]
    [s.note_id for s in sources if hasattr(s, "note_id")]

    content_parts = [
        f"## Question\n{question}\n",
        f"## Synthesis\n{answer}\n",
        "## Sources\n",
    ]
    for s in sources:
        if hasattr(s, "title") and hasattr(s, "note_id"):
            content_parts.append(f"- {s.title}")
    content_parts.append(f"\n## Metadata\n- Graph hops: {graph_hops}")
    content_parts.append(f"- Sources: {len(sources)}")
    content_parts.append(f"- Generated: {now}")

    content = "\n".join(content_parts)

    # Check for duplicate — don't compound the same question twice
    existing = await db.execute_fetchall(
        "SELECT id FROM notes WHERE title LIKE ? AND deleted_at IS NULL LIMIT 1",
        (f"Insight: {question[:60]}%",),
    )
    if existing:
        logger.debug("Skipping compounding: similar insight already exists")
        return None

    # Store as a note
    await db.execute(
        """INSERT INTO notes (id, type, title, content, memory_tier, activation, created_at, updated_at)
           VALUES (?, 'note', ?, ?, 'semantic', 0.8, ?, ?)""",
        (note_id, title, content, now, now),
    )

    # Auto-tag as insight
    tag_id = str(uuid.uuid4())
    await db.execute(
        "INSERT OR IGNORE INTO tags (id, name, color, is_auto) VALUES (?, 'insight', '#a855f7', 1)",
        (tag_id,),
    )
    # Get the actual tag id (might already exist)
    tag_row = await db.execute_fetchall("SELECT id FROM tags WHERE name = 'insight'", ())
    if tag_row:
        await db.execute(
            "INSERT OR IGNORE INTO note_tags (note_id, tag_id, confidence, source) VALUES (?, ?, 1.0, 'compound')",
            (note_id, tag_row[0]["id"]),
        )

    # Create connections to source notes
    for src in sources:
        if hasattr(src, "note_id"):
            conn_id = str(uuid.uuid4())
            await db.execute(
                """INSERT OR IGNORE INTO connections
                   (id, source_note_id, target_note_id, type, strength, explanation, created_at)
                   VALUES (?, ?, ?, 'synthesis', ?, ?, ?)""",
                (
                    conn_id,
                    note_id,
                    src.note_id,
                    min(0.9, getattr(src, "relevance", 0.7)),
                    f"This insight was synthesized from '{getattr(src, 'title', 'note')}'",
                    now,
                ),
            )

    await db.commit()

    # Index embeddings asynchronously
    try:
        from src.ai.embeddings import generate_embeddings

        embeddings = await generate_embeddings([f"{title}\n{content[:500]}"])
        if embeddings and len(embeddings) > 0:
            embedding = embeddings[0]
            import struct

            vector_blob = struct.pack(f"{len(embedding)}f", *embedding)
            emb_id = str(uuid.uuid4())
            await db.execute(
                """INSERT INTO embeddings (id, note_id, chunk_index, vector, model, created_at)
                   VALUES (?, ?, 0, ?, 'all-MiniLM-L6-v2', ?)""",
                (emb_id, note_id, vector_blob, now),
            )
            await db.commit()
            try:
                from src.ai.sqlite_vec_store import sync_note_to_vec_index
                from src.utils.vectors import blob_to_vector

                await sync_note_to_vec_index(note_id, blob_to_vector(vector_blob))
            except Exception as e:
                logger.debug("sqlite-vec sync skipped for compound note: %s", e)
    except Exception as e:
        logger.warning("Failed to embed compounded insight: %s", e)

    # Extract entities from the insight
    try:
        from src.ai.entities import extract_entities

        await extract_entities(note_id)
    except Exception as e:
        logger.warning("Failed to extract entities from insight: %s", e)

    logger.info(
        "Compounded insight: '%s' from %d sources (%d hops)",
        title[:50],
        len(sources),
        graph_hops,
    )

    return {
        "note_id": note_id,
        "title": title,
        "source_count": len(sources),
        "graph_hops": graph_hops,
    }
