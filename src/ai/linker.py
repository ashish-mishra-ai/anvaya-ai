"""Auto-linking — compute semantic connections between notes with AI-powered explanations."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db
from src.utils.vectors import batch_cosine_similarity, blob_to_vector

logger = logging.getLogger("anvaya.ai.linker")

# ── LLM prompt for connection explanation ──

CONNECTION_PROMPT = """Given two notes, explain why they are connected in ONE short sentence (max 15 words).

Pick a type: causal, thematic, temporal, follow-up, contradictory, reference

Reply with ONLY JSON, no other text:
{"explanation": "short sentence here", "type": "causal"}"""


async def _llm_explain(
    source_title: str, source_content: str, target_title: str, target_content: str
) -> tuple[str, str]:
    """Use LLM to generate a semantic explanation of the connection.

    Returns (explanation, connection_type). Falls back to heuristic on failure.
    """
    cfg = get_config()

    # Truncate content to save tokens — first 300 chars is enough for small models
    src_summary = source_content[:300].strip()
    tgt_summary = target_content[:300].strip()

    user_msg = f"""Note A: "{source_title}"
{src_summary}

Note B: "{target_title}"
{tgt_summary}"""

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": CONNECTION_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.1,
            "max_tokens": 100,
        }

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        raw = response.choices[0].message.content.strip()

        # Parse JSON
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()
        data = json.loads(raw)

        explanation = data.get("explanation", "").strip()
        conn_type = data.get("type", "thematic").strip()

        if explanation:
            return explanation, conn_type

    except Exception as e:
        logger.debug("LLM explanation failed, using heuristic: %s", e)

    return "", "semantic"


def _heuristic_explain(
    source_title: str, source_content: str, target_title: str, target_content: str, strength: float
) -> str:
    """Fallback heuristic explanation when LLM is unavailable."""
    import re

    src_lower = (source_title + " " + source_content).lower()
    tgt_lower = (target_title + " " + target_content).lower()
    reasons: list[str] = []

    # Shared people
    common_words = {
        "the",
        "and",
        "for",
        "are",
        "but",
        "not",
        "you",
        "all",
        "can",
        "had",
        "was",
        "one",
        "our",
        "has",
        "his",
        "how",
        "its",
        "may",
        "new",
        "now",
        "see",
        "way",
        "who",
        "did",
        "get",
        "let",
        "say",
        "she",
        "too",
        "use",
        "this",
        "that",
        "with",
        "have",
        "from",
        "they",
        "been",
        "will",
        "each",
        "make",
        "like",
        "just",
        "over",
        "such",
        "take",
        "year",
        "them",
        "some",
        "time",
        "very",
        "when",
        "what",
        "your",
        "also",
        "could",
        "other",
        "about",
        "which",
        "their",
        "would",
        "there",
        "these",
        "than",
        "first",
        "should",
        "where",
        "those",
        "need",
        "status",
        "context",
        "decision",
        "table",
        "metric",
        "current",
        "target",
        "impact",
        "notes",
        "action",
        "items",
        "meeting",
        "reading",
        "chapter",
        "self",
        "week",
        "month",
        "team",
        "project",
        "plan",
        "idea",
        "daily",
        "sprint",
        "demo",
        "book",
        "staff",
        "data",
        "model",
        "system",
        "march",
        "april",
    }

    def extract_names(text: str) -> set[str]:
        names = set()
        for m in re.finditer(r"\b([A-Z][a-z]{1,15})\s+([A-Z][a-z]{1,15})\b", text):
            if m.group(1).lower() not in common_words and m.group(2).lower() not in common_words:
                names.add(f"{m.group(1)} {m.group(2)}")
        return names

    shared_names = extract_names(source_content) & extract_names(target_content)
    if shared_names:
        reasons.append(f"Both mention {', '.join(sorted(shared_names)[:2])}")

    # Shared topics
    topic_patterns = {
        "fraud scoring": r"fraud\s+scor",
        "latency": r"latenc|p99|checkout.*slow",
        "SRE": r"\bsre\b|site.reliability|on.call",
        "hiring": r"hiring|recruit",
        "burnout": r"burnout|exhausti|overwork",
        "developer platform": r"developer\s+platform|self.service",
        "leadership": r"leadership|lead(?:ing|er)",
        "architecture": r"architectur|system\s+design",
        "ML model": r"ml\s+model|xgboost|machine\s+learning",
        "promotion": r"promot(?:ion|e)",
    }
    shared = [t for t, p in topic_patterns.items() if re.search(p, src_lower) and re.search(p, tgt_lower)]
    if shared:
        reasons.append(f"Shared themes: {', '.join(shared[:2])}")

    if not reasons:
        if strength >= 0.6:
            reasons.append("Strong semantic similarity")
        elif strength >= 0.4:
            reasons.append("Moderate topical overlap")
        else:
            reasons.append("Related concepts")

    return " · ".join(reasons[:3])


async def auto_link(note_id: str) -> int:
    """Auto-link a note to related notes using embeddings + AI explanations.

    1. Embedding similarity finds the top-5 related notes (fast, free)
    2. LLM generates rich explanations of WHY they're connected (smart)
    3. Falls back to heuristic explanations if LLM unavailable

    Returns the number of connections created.
    """
    db = await get_db()
    get_config()

    # Get source note
    note_rows = await db.execute_fetchall(
        "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not note_rows:
        return 0

    source_title = note_rows[0]["title"]
    source_content = note_rows[0]["content"] or ""

    # Get source embedding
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

    # Deduplicate by note_id
    seen: set[str] = set()
    unique_rows = []
    for r in other_rows:
        if r["note_id"] not in seen:
            seen.add(r["note_id"])
            unique_rows.append(r)

    note_ids = [r["note_id"] for r in unique_rows]
    vectors = [blob_to_vector(r["vector"]) for r in unique_rows]
    similarities = batch_cosine_similarity(query_vec, vectors)

    # Top-5 with similarity > 0.3
    ranked = sorted(zip(note_ids, similarities, strict=False), key=lambda x: x[1], reverse=True)
    top_links = [(nid, sim) for nid, sim in ranked if sim > 0.3][:5]

    # Fetch target note details
    target_details: dict[str, tuple[str, str]] = {}
    if top_links:
        target_ids = [nid for nid, _ in top_links]
        placeholders = ",".join("?" * len(target_ids))
        target_rows = await db.execute_fetchall(
            f"SELECT id, title, content FROM notes WHERE id IN ({placeholders})",
            target_ids,
        )
        for r in target_rows:
            target_details[r["id"]] = (r["title"], r["content"] or "")

    # Remove old connections
    await db.execute(
        "DELETE FROM connections WHERE source_note_id = ? AND type IN ('semantic', 'causal', 'thematic', 'temporal', 'follow-up', 'contradictory', 'reference')",
        (note_id,),
    )

    # Create connections with AI explanations
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    created = 0

    for target_id, strength in top_links:
        tgt_title, tgt_content = target_details.get(target_id, ("", ""))

        # Try LLM explanation first, fall back to heuristic
        explanation, conn_type = await _llm_explain(source_title, source_content, tgt_title, tgt_content)

        if not explanation:
            explanation = _heuristic_explain(source_title, source_content, tgt_title, tgt_content, strength)
            conn_type = "semantic"

        conn_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO connections (id, source_note_id, target_note_id, type, strength, explanation, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (conn_id, note_id, target_id, conn_type, strength, explanation, now),
        )
        created += 1

    await db.commit()
    logger.info("Auto-linked note %s — created %d connections (AI-powered)", note_id, created)
    return created
