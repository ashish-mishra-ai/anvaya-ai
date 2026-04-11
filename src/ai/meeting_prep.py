"""Pre-Meeting Prep — generate preparation materials for upcoming meetings."""

from __future__ import annotations

import contextlib
import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.meeting_prep")


async def generate_meeting_prep(meeting_id: str) -> dict:
    """Generate pre-meeting preparation materials.

    Given a meeting object, gathers:
    - Previous meetings with the same attendees
    - Pending action items assigned to attendees
    - Related notes/decisions (semantic search on meeting title)
    - Threads related to the topic

    Synthesizes suggested talking points via LLM.
    Stores result as a digest (type='meeting_prep').
    """
    cfg = get_config()
    db = await get_db()
    now = datetime.now(UTC)

    # ---------- Fetch the meeting object ----------

    # Try objects table first, then notes table
    meeting = None
    meeting_rows = await db.execute_fetchall(
        """SELECT id, type, title, content, metadata, created_at, updated_at
           FROM objects
           WHERE id = ? AND deleted_at IS NULL""",
        (meeting_id,),
    )

    if meeting_rows:
        r = meeting_rows[0]
        metadata = {}
        if r["metadata"]:
            with contextlib.suppress(json.JSONDecodeError, TypeError):
                metadata = json.loads(r["metadata"]) if isinstance(r["metadata"], str) else r["metadata"]
        meeting = {
            "id": r["id"],
            "type": r["type"],
            "title": r["title"],
            "content": r["content"] or "",
            "metadata": metadata,
            "created_at": r["created_at"],
        }
    else:
        # Fallback to notes table
        note_rows = await db.execute_fetchall(
            """SELECT id, type, title, content, created_at
               FROM notes
               WHERE id = ? AND type = 'meeting' AND deleted_at IS NULL""",
            (meeting_id,),
        )
        if note_rows:
            r = note_rows[0]
            meeting = {
                "id": r["id"],
                "type": r["type"],
                "title": r["title"],
                "content": r["content"] or "",
                "metadata": {},
                "created_at": r["created_at"],
            }

    if not meeting:
        raise ValueError(f"Meeting not found: {meeting_id}")

    # ---------- Extract attendees ----------

    attendees = meeting["metadata"].get("attendees", [])
    # Attendees could be a list of strings or a list of dicts with 'name'
    attendee_names = []
    for a in attendees:
        if isinstance(a, str):
            attendee_names.append(a)
        elif isinstance(a, dict):
            attendee_names.append(a.get("name", str(a)))

    # ---------- Find previous meetings with same attendees ----------

    previous_meetings = []
    if attendee_names:
        # Search objects table for meetings containing attendee names in metadata
        all_meetings = await db.execute_fetchall(
            """SELECT id, title, content, metadata, created_at
               FROM objects
               WHERE type = 'meeting' AND id != ? AND deleted_at IS NULL
               ORDER BY created_at DESC LIMIT 50""",
            (meeting_id,),
        )

        for m in all_meetings:
            m_metadata = {}
            if m["metadata"]:
                with contextlib.suppress(json.JSONDecodeError, TypeError):
                    m_metadata = json.loads(m["metadata"]) if isinstance(m["metadata"], str) else m["metadata"]
            m_attendees = m_metadata.get("attendees", [])
            m_names = []
            for a in m_attendees:
                if isinstance(a, str):
                    m_names.append(a.lower())
                elif isinstance(a, dict):
                    m_names.append(a.get("name", "").lower())

            # Check for overlap
            overlap = [n for n in attendee_names if n.lower() in m_names]
            if overlap:
                previous_meetings.append(
                    {
                        "id": m["id"],
                        "title": m["title"],
                        "content": (m["content"] or "")[:500],
                        "date": m["created_at"],
                        "shared_attendees": overlap,
                    }
                )
    previous_meetings = previous_meetings[:10]

    # Also check notes table for meeting-type notes
    if not previous_meetings:
        meeting_notes = await db.execute_fetchall(
            """SELECT id, title, content, created_at
               FROM notes
               WHERE type = 'meeting' AND id != ? AND deleted_at IS NULL
               ORDER BY created_at DESC LIMIT 10""",
            (meeting_id,),
        )
        # For notes, do keyword match on attendee names in content
        for m in meeting_notes:
            content_lower = (m["content"] or "").lower()
            matching = [n for n in attendee_names if n.lower() in content_lower]
            if matching:
                previous_meetings.append(
                    {
                        "id": m["id"],
                        "title": m["title"],
                        "content": (m["content"] or "")[:500],
                        "date": m["created_at"],
                        "shared_attendees": matching,
                    }
                )

    # ---------- Find pending action items for attendees ----------

    attendee_actions = []
    if attendee_names:
        # Build query for assignees
        placeholders = ",".join("?" for _ in attendee_names)
        action_rows = await db.execute_fetchall(
            f"""SELECT a.id, a.text, a.assignee, a.due_date, a.status, n.title as note_title
                FROM action_items a
                LEFT JOIN notes n ON a.note_id = n.id
                WHERE a.status = 'todo'
                  AND LOWER(a.assignee) IN ({placeholders})
                ORDER BY a.due_date NULLS LAST""",
            [n.lower() for n in attendee_names],
        )
        attendee_actions = [
            {
                "id": a["id"],
                "text": a["text"],
                "assignee": a["assignee"],
                "due_date": a["due_date"],
                "note_title": a.get("note_title"),
            }
            for a in action_rows
        ]

    # ---------- Semantic search for related notes/decisions ----------

    related_items = []
    try:
        from src.ai.embeddings import generate_embeddings
        from src.utils.vectors import batch_cosine_similarity, blob_to_vector

        query_text = f"{meeting['title']} {meeting['content'][:300]}"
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
                (meeting_id,),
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
                    if sim > 0.25:
                        related_items.append(
                            {
                                "id": r["note_id"],
                                "title": r["title"],
                                "type": r["type"],
                                "relevance": round(sim, 3),
                                "excerpt": (r["content"] or "")[:300],
                            }
                        )
    except Exception as e:
        logger.warning("Semantic search for meeting prep failed: %s", e)

    # ---------- Find related threads ----------

    related_threads = []
    try:
        thread_rows = await db.execute_fetchall(
            """SELECT o.id, o.title, o.content, o.created_at
               FROM objects o
               WHERE o.type = 'thread' AND o.deleted_at IS NULL
               ORDER BY o.updated_at DESC LIMIT 50"""
        )
        title_lower = meeting["title"].lower()
        title_words = set(w for w in title_lower.split() if len(w) > 3)
        for t in thread_rows:
            t_title_lower = (t["title"] or "").lower()
            t_content_lower = (t["content"] or "").lower()
            matching_words = [w for w in title_words if w in t_title_lower or w in t_content_lower]
            if len(matching_words) >= 1:
                related_threads.append(
                    {
                        "id": t["id"],
                        "title": t["title"],
                        "matching_keywords": matching_words,
                        "created_at": t["created_at"],
                    }
                )
        related_threads = related_threads[:5]
    except Exception as e:
        logger.warning("Thread search for meeting prep failed: %s", e)

    # ---------- Build LLM context ----------

    sections = []
    sections.append(f"# Meeting: {meeting['title']}")
    sections.append(f"Date: {meeting['created_at']}")
    if attendee_names:
        sections.append(f"Attendees: {', '.join(attendee_names)}")
    if meeting["content"]:
        sections.append(f"\nAgenda/Notes:\n{meeting['content'][:1000]}")

    if previous_meetings:
        sections.append(f"\n## Previous Meetings with Same People ({len(previous_meetings)})")
        for pm in previous_meetings[:5]:
            sections.append(f'- "{pm["title"]}" ({pm["date"]}) — shared: {", ".join(pm["shared_attendees"])}')
            if pm["content"]:
                sections.append(f"  {pm['content'][:200]}")

    if attendee_actions:
        sections.append(f"\n## Pending Actions for Attendees ({len(attendee_actions)})")
        for a in attendee_actions[:10]:
            due = f" (due: {a['due_date']})" if a["due_date"] else ""
            sections.append(f"- [{a['assignee']}] {a['text']}{due}")

    if related_items:
        sections.append(f"\n## Related Notes & Decisions ({len(related_items)})")
        for item in related_items[:7]:
            sections.append(f'- [{item["type"]}] "{item["title"]}" (relevance: {item["relevance"]})')
            if item["excerpt"]:
                sections.append(f"  {item['excerpt'][:150]}")

    if related_threads:
        sections.append(f"\n## Related Threads ({len(related_threads)})")
        for t in related_threads:
            sections.append(f'- "{t["title"]}" (keywords: {", ".join(t["matching_keywords"])})')

    context = "\n".join(sections)

    # ---------- Synthesize with LLM ----------

    prompt = f"""You are Anvaya, a personal knowledge assistant. Generate a pre-meeting preparation brief.

{context}

Create a meeting prep with these sections:
1. **Meeting Overview** — who, what, when
2. **History** — summary of previous interactions with these people
3. **Open Items** — pending action items relevant to this meeting
4. **Context** — key related notes, decisions, and threads
5. **Suggested Talking Points** — 3-5 things to bring up based on the data
6. **Questions to Consider** — things the user might want to ask or address

Be concise, practical, and insightful. Use markdown formatting."""

    prep_content: str
    try:
        from litellm import acompletion

        provider = cfg.ai.provider
        model_name = cfg.ai.model

        if provider == "ollama":
            model = f"ollama/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a helpful personal knowledge assistant specializing in meeting preparation.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_base=cfg.ai.api_base,
                temperature=0.5,
                max_tokens=2000,
            )
        else:
            model = f"{provider}/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a helpful personal knowledge assistant specializing in meeting preparation.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_key=cfg.ai.api_key,
                temperature=0.5,
                max_tokens=2000,
            )

        prep_content = response.choices[0].message.content.strip()
    except Exception as e:
        logger.error("LLM synthesis for meeting prep failed: %s", e)
        prep_content = f"# Meeting Prep — {meeting['title']}\n\n{context}"

    # ---------- Build structured response ----------

    structured = {
        "meeting_id": meeting_id,
        "meeting_title": meeting["title"],
        "attendees": attendee_names,
        "previous_meetings": previous_meetings[:5],
        "pending_actions": attendee_actions[:10],
        "related_items": related_items[:10],
        "related_threads": related_threads[:5],
    }

    # ---------- Store as digest ----------

    digest_id = str(uuid.uuid4())
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """INSERT INTO digests (id, type, title, content, metadata, period_start, period_end, created_at)
           VALUES (?, 'meeting_prep', ?, ?, ?, ?, ?, ?)""",
        (
            digest_id,
            f"Meeting Prep — {meeting['title']}",
            prep_content,
            json.dumps(structured),
            now_str[:10],
            now_str[:10],
            now_str,
        ),
    )
    await db.commit()

    logger.info("Generated meeting prep %s for meeting %s", digest_id, meeting_id)

    return {
        "id": digest_id,
        "meeting_id": meeting_id,
        "title": f"Meeting Prep — {meeting['title']}",
        "content": prep_content,
        "data": structured,
        "created_at": now_str,
    }
