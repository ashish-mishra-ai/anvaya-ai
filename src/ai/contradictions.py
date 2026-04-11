"""Contradiction Detection — find conflicting information across the knowledge base."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.contradictions")


async def detect_contradictions(object_id: str) -> list[dict]:
    """Check if an object contradicts existing knowledge.

    Finds semantically similar objects using embedding search,
    then sends pairs to LLM for contradiction analysis.
    Stores found contradictions as connection type='contradiction'.

    Returns list of contradictions with source_id, target_id, explanation.
    """
    cfg = get_config()
    db = await get_db()
    now = datetime.now(UTC)
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    # ---------- Fetch the source object ----------

    source = None
    # Try objects table first
    obj_rows = await db.execute_fetchall(
        """SELECT id, type, title, content, metadata
           FROM objects
           WHERE id = ? AND deleted_at IS NULL""",
        (object_id,),
    )

    if obj_rows:
        r = obj_rows[0]
        source = {
            "id": r["id"],
            "type": r["type"],
            "title": r["title"],
            "content": r["content"] or "",
        }
    else:
        # Fallback to notes table
        note_rows = await db.execute_fetchall(
            """SELECT id, type, title, content
               FROM notes
               WHERE id = ? AND deleted_at IS NULL""",
            (object_id,),
        )
        if note_rows:
            r = note_rows[0]
            source = {
                "id": r["id"],
                "type": r["type"],
                "title": r["title"],
                "content": r["content"] or "",
            }

    if not source:
        raise ValueError(f"Object not found: {object_id}")

    if not source["content"].strip():
        logger.info("Object %s has no content — skipping contradiction check", object_id)
        return []

    # ---------- Find semantically similar objects ----------

    similar_objects = []
    try:
        from src.ai.embeddings import generate_embeddings
        from src.utils.vectors import batch_cosine_similarity, blob_to_vector

        query_text = f"{source['title']} {source['content'][:500]}"
        query_vecs = await generate_embeddings([query_text])

        if query_vecs:
            query_vec = query_vecs[0]

            # Fetch all embeddings
            emb_rows = await db.execute_fetchall(
                """SELECT e.note_id, e.vector, n.title, n.type, n.content
                   FROM embeddings e
                   JOIN notes n ON e.note_id = n.id
                   WHERE n.deleted_at IS NULL AND e.note_id != ?
                   ORDER BY e.chunk_index""",
                (object_id,),
            )

            if emb_rows:
                # Deduplicate by note_id
                seen: set[str] = set()
                unique = []
                for r in emb_rows:
                    if r["note_id"] not in seen:
                        seen.add(r["note_id"])
                        unique.append(r)

                vectors = [blob_to_vector(r["vector"]) for r in unique]
                similarities = batch_cosine_similarity(query_vec, vectors)

                ranked = sorted(
                    zip(unique, similarities, strict=False),
                    key=lambda x: x[1],
                    reverse=True,
                )

                for r, sim in ranked[:10]:
                    if sim > 0.2:
                        similar_objects.append(
                            {
                                "id": r["note_id"],
                                "title": r["title"],
                                "type": r["type"],
                                "content": r["content"] or "",
                                "similarity": round(sim, 3),
                            }
                        )
    except Exception as e:
        logger.warning("Semantic search for contradictions failed: %s", e)
        # Fallback: use recent objects of the same type
        fallback_rows = await db.execute_fetchall(
            """SELECT id, type, title, content FROM notes
               WHERE deleted_at IS NULL AND id != ?
                 AND type IN ('decision', 'note')
               ORDER BY updated_at DESC LIMIT 10""",
            (object_id,),
        )
        similar_objects = [
            {
                "id": r["id"],
                "title": r["title"],
                "type": r["type"],
                "content": r["content"] or "",
                "similarity": 0.0,
            }
            for r in fallback_rows
        ]

    if not similar_objects:
        logger.info("No similar objects found for contradiction check on %s", object_id)
        return []

    # ---------- Check each pair for contradictions via LLM ----------

    contradictions = []

    try:
        from litellm import acompletion

        provider = cfg.ai.provider
        model_name = cfg.ai.model

        for target in similar_objects:
            # Skip objects with very little content
            if len(target["content"].strip()) < 20:
                continue

            comparison_prompt = f"""Compare these two pieces of information. Do they contradict each other?

**Document A** (type: {source["type"]}):
Title: {source["title"]}
Content: {source["content"][:800]}

**Document B** (type: {target["type"]}):
Title: {target["title"]}
Content: {target["content"][:800]}

Respond in JSON format:
{{"contradiction": true/false, "explanation": "..."}}

If they contradict each other, explain the specific contradiction clearly.
If they don't contradict, set explanation to "no contradiction".
Only flag genuine contradictions — not mere differences in topic or perspective."""

            try:
                if provider == "ollama":
                    model = f"ollama/{model_name}"
                    response = await acompletion(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are a precise fact-checker. Analyze texts for contradictions. Respond only with valid JSON.",
                            },
                            {"role": "user", "content": comparison_prompt},
                        ],
                        api_base=cfg.ai.api_base,
                        temperature=0.1,
                        max_tokens=500,
                    )
                else:
                    model = f"{provider}/{model_name}"
                    response = await acompletion(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are a precise fact-checker. Analyze texts for contradictions. Respond only with valid JSON.",
                            },
                            {"role": "user", "content": comparison_prompt},
                        ],
                        api_key=cfg.ai.api_key,
                        temperature=0.1,
                        max_tokens=500,
                    )

                answer_text = response.choices[0].message.content.strip()

                # Parse JSON response (handle markdown code blocks)
                if answer_text.startswith("```"):
                    lines = answer_text.split("\n")
                    answer_text = "\n".join(line for line in lines if not line.startswith("```"))

                answer = json.loads(answer_text)

                if answer.get("contradiction", False):
                    contradiction = {
                        "source_id": object_id,
                        "target_id": target["id"],
                        "source_title": source["title"],
                        "target_title": target["title"],
                        "explanation": answer.get("explanation", "Contradiction detected"),
                        "similarity": target.get("similarity", 0.0),
                    }
                    contradictions.append(contradiction)

                    # Store as connection
                    conn_id = str(uuid.uuid4())
                    await db.execute(
                        """INSERT OR IGNORE INTO connections
                           (id, source_note_id, target_note_id, type, strength, explanation, created_at)
                           VALUES (?, ?, ?, 'contradiction', ?, ?, ?)""",
                        (
                            conn_id,
                            object_id,
                            target["id"],
                            target.get("similarity", 0.5),
                            answer.get("explanation", "Contradiction detected"),
                            now_str,
                        ),
                    )

            except json.JSONDecodeError:
                logger.warning(
                    "Failed to parse LLM response for contradiction check %s vs %s",
                    object_id,
                    target["id"],
                )
            except Exception as e:
                logger.warning("Contradiction check failed for %s vs %s: %s", object_id, target["id"], e)

        await db.commit()

    except ImportError:
        logger.error("litellm not available — cannot run contradiction detection")
        raise RuntimeError("LLM not available for contradiction detection") from None
    except Exception as e:
        logger.error("Contradiction detection failed: %s", e)
        raise

    logger.info(
        "Contradiction check for %s: %d contradictions found among %d candidates",
        object_id,
        len(contradictions),
        len(similar_objects),
    )

    return contradictions


async def list_contradictions(limit: int = 50) -> list[dict]:
    """List all detected contradictions."""
    db = await get_db()

    rows = await db.execute_fetchall(
        """SELECT c.id, c.source_note_id, c.target_note_id, c.strength,
                  c.explanation, c.created_at,
                  n1.title as source_title, n1.type as source_type,
                  n2.title as target_title, n2.type as target_type
           FROM connections c
           LEFT JOIN notes n1 ON c.source_note_id = n1.id
           LEFT JOIN notes n2 ON c.target_note_id = n2.id
           WHERE c.type = 'contradiction'
           ORDER BY c.created_at DESC LIMIT ?""",
        (limit,),
    )

    return [
        {
            "id": r["id"],
            "source_id": r["source_note_id"],
            "target_id": r["target_note_id"],
            "source_title": r["source_title"],
            "target_title": r["target_title"],
            "source_type": r["source_type"],
            "target_type": r["target_type"],
            "explanation": r["explanation"],
            "strength": r["strength"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]
