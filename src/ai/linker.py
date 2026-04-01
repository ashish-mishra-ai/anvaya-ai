"""Auto-linking — compute semantic connections between notes with explanations."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from src.database import get_db
from src.utils.vectors import batch_cosine_similarity, blob_to_vector

logger = logging.getLogger("anvaya.ai.linker")


def _generate_explanation(source_title: str, source_content: str,
                          target_title: str, target_content: str,
                          strength: float) -> str:
    """Generate a human-readable explanation of why two notes are connected.
    
    Uses lightweight heuristics — shared entities, themes, and content overlap.
    No LLM call needed; fast and deterministic.
    """
    src_lower = (source_title + " " + source_content).lower()
    tgt_lower = (target_title + " " + target_content).lower()
    
    reasons: list[str] = []
    
    # 1. Find shared people (proper nouns that appear in both)
    import re
    # Extract capitalized words that look like names (2+ chars, not common words)
    common_words = {
        'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had',
        'her', 'was', 'one', 'our', 'out', 'has', 'his', 'how', 'its', 'may',
        'new', 'now', 'old', 'see', 'way', 'who', 'did', 'get', 'let', 'say',
        'she', 'too', 'use', 'this', 'that', 'with', 'have', 'from', 'they',
        'been', 'will', 'each', 'make', 'like', 'just', 'over', 'such', 'take',
        'year', 'them', 'some', 'time', 'very', 'when', 'what', 'your', 'also',
        'after', 'could', 'other', 'about', 'which', 'their', 'would', 'there',
        'these', 'than', 'first', 'been', 'should', 'where', 'those', 'need',
        'status', 'context', 'decision', 'option', 'table', 'metric', 'current',
        'target', 'impact', 'expected', 'outcome', 'approved', 'notes', 'action',
        'items', 'meeting', 'attendees', 'reading', 'chapter', 'key', 'self',
        'week', 'month', 'march', 'april', 'monday', 'tuesday', 'wednesday',
        'thursday', 'friday', 'connection', 'made', 'think', 'about', 'work',
        'team', 'project', 'plan', 'idea', 'daily', 'sprint', 'demo',
        'book', 'staff', 'engineer', 'senior', 'lead', 'tech', 'code',
        'data', 'model', 'score', 'risk', 'tier', 'check', 'system',
        'service', 'platform', 'build', 'ship', 'deploy', 'test', 'quick',
        'capture', 'deep', 'dive', 'analysis', 'architecture', 'design',
        'health', 'pulse', 'survey', 'results', 'dimension', 'trend',
        'wins', 'themes', 'open', 'thinking', 'vision', 'three',
        'reflection', 'learned', 'section', 'potential', 'savings',
    }
    
    def extract_names(text: str) -> set[str]:
        """Extract likely person names from text."""
        names = set()
        # Match "FirstName LastName" patterns
        for m in re.finditer(r'\b([A-Z][a-z]{1,15})\s+([A-Z][a-z]{1,15})\b', text):
            full = f"{m.group(1)} {m.group(2)}"
            if m.group(1).lower() not in common_words and m.group(2).lower() not in common_words:
                names.add(full)
        # Also match single capitalized names preceded by common role patterns
        for m in re.finditer(r'(?:with|asked|told|said|from|by|for)\s+([A-Z][a-z]{2,15})\b', text):
            if m.group(1).lower() not in common_words:
                names.add(m.group(1))
        return names
    
    src_names = extract_names(source_content)
    tgt_names = extract_names(target_content)
    shared_names = src_names & tgt_names
    if shared_names:
        names_str = ", ".join(sorted(shared_names)[:3])
        reasons.append(f"Both mention {names_str}")
    
    # 2. Find shared topics/themes
    topic_patterns = {
        'fraud scoring': r'fraud\s+scor',
        'latency': r'latenc|p99|p50|checkout.*slow|slow.*checkout',
        'SRE': r'\bsre\b|site.reliability|on.call|incident',
        'hiring': r'hiring|recruit|job\s+(?:posting|req)|interview',
        'burnout': r'burnout|exhausti|overwork|overload|55\s+hours',
        'developer platform': r'developer\s+platform|internal.*platform|self.service|infra.*task',
        'leadership': r'leadership|lead(?:ing|er)|manage(?:ment|r)|mentor|grow(?:th|ing)',
        'architecture': r'architectur|system\s+design|tier(?:ed)?|microservice',
        'ML model': r'ml\s+model|xgboost|machine\s+learning|inference|training.*model',
        'team health': r'team\s+health|pulse\s+survey|engagement|morale',
        'promotion': r'promot(?:ion|e|ing)|career.*growth|senior\s+engineer|staff\s+engineer',
        'cost reduction': r'cost\s+(?:reduc|sav)|api\s+cost|\$\d+.*(?:month|year|annual)',
        'book insights': r'book\s+notes?|chapter\s+\d|reading|key\s+takeaway',
        'sprint': r'sprint\s+demo|shipped|went\s+live|production|deploy(?:ed|ment)',
        'tech talk': r'tech\s+talk|presentation|company.wide|all.hands',
        'retrospective': r'retro(?:spective)?|lessons?\s+learned|what.*differently',
        'revenue': r'revenue|conversion|annualized|\$\d+.*million|\d+[mk]\b',
        'contract': r'contract(?:or|ual)?|vendor|riskshield|api\s+(?:call|key)',
    }
    
    shared_topics = []
    for topic, pattern in topic_patterns.items():
        if re.search(pattern, src_lower) and re.search(pattern, tgt_lower):
            shared_topics.append(topic)
    
    if shared_topics:
        if len(shared_topics) == 1:
            reasons.append(f"Both discuss {shared_topics[0]}")
        elif len(shared_topics) == 2:
            reasons.append(f"Shared themes: {shared_topics[0]} and {shared_topics[1]}")
        else:
            reasons.append(f"Shared themes: {', '.join(shared_topics[:2])}, and {len(shared_topics)-2} more")
    
    # 3. Check for temporal/causal references
    if any(phrase in tgt_lower for phrase in ['see notes from', 'see 1:1', 'from march', 'last week', 'from my']):
        reasons.append("References earlier notes directly")
    if any(phrase in src_lower for phrase in ['see notes from', 'see 1:1', 'from march', 'last week', 'from my']):
        reasons.append("Referenced by this note")
    
    # 4. Check for action item → resolution patterns
    src_has_action = bool(re.search(r'\[ \]|\baction\s+item|\btodo\b', src_lower))
    tgt_has_done = bool(re.search(r'\[x\]|completed|shipped|resolved|done\b', tgt_lower))
    if src_has_action and tgt_has_done:
        reasons.append("Action items from this note may be resolved here")
    
    # 5. Strength-based fallback
    if not reasons:
        if strength >= 0.7:
            reasons.append("Strong semantic similarity in themes and vocabulary")
        elif strength >= 0.5:
            reasons.append("Moderate topical overlap in content")
        else:
            reasons.append("Related concepts discussed")
    
    return " · ".join(reasons[:3])


async def auto_link(note_id: str) -> int:
    """Auto-link a note to related notes based on embedding similarity.

    Removes old semantic connections for this note and creates new ones
    for the top-5 most similar notes with similarity > 0.3.
    Generates human-readable explanations for each connection.

    Returns the number of connections created.
    """
    db = await get_db()

    # Get this note's embedding and content
    note_rows = await db.execute_fetchall(
        "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
        (note_id,),
    )
    if not note_rows:
        return 0
    
    source_title = note_rows[0]["title"]
    source_content = note_rows[0]["content"] or ""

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

    # Fetch target note details for explanation generation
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

    # Remove old semantic connections for this note
    await db.execute(
        "DELETE FROM connections WHERE source_note_id = ? AND type = 'semantic'",
        (note_id,),
    )

    # Create new connections with explanations
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    created = 0
    for target_id, strength in top_links:
        tgt_title, tgt_content = target_details.get(target_id, ("", ""))
        explanation = _generate_explanation(
            source_title, source_content, tgt_title, tgt_content, strength
        )
        
        conn_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO connections (id, source_note_id, target_note_id, type, strength, explanation, created_at)
               VALUES (?, ?, ?, 'semantic', ?, ?, ?)""",
            (conn_id, note_id, target_id, strength, explanation, now),
        )
        created += 1

    await db.commit()
    logger.info("Auto-linked note %s — created %d connections", note_id, created)
    return created
