"""Background task runner — wraps AI operations for FastAPI BackgroundTasks."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db
from src.utils.vectors import vector_to_blob

logger = logging.getLogger("anvaya.ai.tasks")


async def _store_embedding(note_id: str) -> bool:
    """Generate and store embedding for a note.

    Returns True if successful.
    """
    db = await get_db()

    # Fetch note content
    rows = await db.execute_fetchall(
        "SELECT title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not rows:
        return False

    title = rows[0]["title"]
    content = rows[0]["content"]
    text = f"{title}\n\n{content}".strip()

    if not text:
        return False

    try:
        from src.ai.embeddings import generate_embeddings

        cfg = get_config()
        embeddings = await generate_embeddings([text])

        if not embeddings:
            return False

        vector_blob = vector_to_blob(embeddings[0])

        # Remove old embeddings for this note
        await db.execute("DELETE FROM embeddings WHERE note_id = ?", (note_id,))

        # Store new embedding
        emb_id = str(uuid.uuid4())
        now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            """INSERT INTO embeddings (id, note_id, chunk_index, vector, model, created_at)
               VALUES (?, ?, 0, ?, ?, ?)""",
            (emb_id, note_id, vector_blob, cfg.embeddings.model, now),
        )
        await db.commit()
        try:
            from src.ai.sqlite_vec_store import sync_note_to_vec_index
            from src.utils.vectors import blob_to_vector

            await sync_note_to_vec_index(note_id, blob_to_vector(vector_blob))
        except Exception as e:
            logger.debug("sqlite-vec sync skipped: %s", e)
        logger.debug("Stored embedding for note %s", note_id)
        return True

    except Exception as e:
        logger.warning("Embedding generation failed for note %s: %s", note_id, e)
        return False


async def process_note(note_id: str) -> None:
    """Run all AI processing for a note: embedding, auto-link, auto-tag, meeting extraction.

    This is the main entry point called by BackgroundTasks after note create/update.
    Errors are logged but never raised — background tasks must not crash the server.
    """
    cfg = get_config()
    db = await get_db()

    # Record AI job
    job_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        """INSERT INTO ai_jobs (id, type, status, note_id, created_at)
           VALUES (?, 'process_note', 'running', ?, ?)""",
        (job_id, note_id, now),
    )
    await db.commit()

    try:
        # 1. Generate and store embedding
        embedding_ok = await _store_embedding(note_id)

        # 2. Auto-link (requires embedding)
        if embedding_ok and cfg.features.auto_link:
            try:
                from src.ai.linker import auto_link

                await auto_link(note_id)
            except Exception as e:
                logger.warning("Auto-link failed for note %s: %s", note_id, e)

        # 3. Auto-tag (requires LLM)
        if cfg.features.auto_tag:
            try:
                from src.ai.tagger import auto_tag

                await auto_tag(note_id)
            except Exception as e:
                logger.warning("Auto-tag failed for note %s: %s", note_id, e)

        # 3.5. Entity extraction (requires LLM)
        try:
            from src.ai.entities import extract_entities

            await extract_entities(note_id)
        except Exception as e:
            logger.warning("Entity extraction failed for note %s: %s", note_id, e)

        # 4. Meeting intelligence (only for meeting-type notes)
        if cfg.features.meeting_intelligence:
            try:
                from src.ai.meeting import extract_meeting_data

                await extract_meeting_data(note_id)
            except Exception as e:
                logger.warning("Meeting extraction failed for note %s: %s", note_id, e)

        # Mark job as completed
        completed_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            "UPDATE ai_jobs SET status = 'completed', completed_at = ? WHERE id = ?",
            (completed_at, job_id),
        )
        await db.commit()
        logger.info("Background processing completed for note %s", note_id)

    except Exception as e:
        logger.error("Background processing failed for note %s: %s", note_id, e)
        try:
            completed_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
            await db.execute(
                "UPDATE ai_jobs SET status = 'failed', result = ?, completed_at = ? WHERE id = ?",
                (str(e), completed_at, job_id),
            )
            await db.commit()
        except Exception:
            pass  # Don't let job tracking failure mask the real error
