"""Auto-linking — compute semantic connections between notes."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.database import get_db
from src.utils.vectors import batch_cosine_similarity, blob_to_vector

logger = logging.getLogger("anvaya.ai.linker")


async def auto_link(note_id: str) -> int:
    """Auto-link a note to related notes based on embedding similarity.

    Removes old semantic connections for this note and creates new ones
    for the top-5 most similar notes with similarity > 0.3.

    Returns the number of connections created.
    """
    db = await get_db()

    # Get this note's embedding
    note_emb_rows = await db.execute_fetchall(
        "SELECT vector FROM embeddings WHERE note_id = ? ORDER BY chunk_index LIMIT 1",
        (note_id,),
    )
    if not note_emb_rows:
        logger.debug("No embedding for note %s — skipping auto-link", note_id)
        return 0

    query_vec = blob_to_vector(note_emb_rows[0]["vector"])

    # Fetch all other note embeddings
    other_rows = await db.execute_fetchall(
        """SELECT e.note_id, e.vector
           FROM embeddings e
           JOIN notes n ON e.note_id = n.id
           WHERE e.note_id != ? AND n.deleted_at IS NULL
           ORDER BY e.chunk_index""",
        (note_id,),
    )

    if not other_rows:
        return 0

    # Deduplicate by note_id — keep first chunk (chunk_index=0)
    seen: set[str] = set()
    unique_rows = []
    for r in other_rows:
        if r["note_id"] not in seen:
            seen.add(r["note_id"])
            unique_rows.append(r)

    note_ids = [r["note_id"] for r in unique_rows]
    vectors = [blob_to_vector(r["vector"]) for r in unique_rows]
    similarities = batch_cosine_similarity(query_vec, vectors)

    # Get top-5 with similarity > 0.3
    ranked = sorted(
        zip(note_ids, similarities), key=lambda x: x[1], reverse=True
    )
    top_links = [(nid, sim) for nid, sim in ranked if sim > 0.3][:5]

    # Remove old semantic connections for this note
    await db.execute(
        "DELETE FROM connections WHERE source_note_id = ? AND type = 'semantic'",
        (note_id,),
    )

    # Create new connections
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    created = 0
    for target_id, strength in top_links:
        conn_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO connections (id, source_note_id, target_note_id, type, strength, created_at)
               VALUES (?, ?, ?, 'semantic', ?, ?)""",
            (conn_id, note_id, target_id, strength, now),
        )
        created += 1

    await db.commit()
    logger.info("Auto-linked note %s — created %d connections", note_id, created)
    return created
