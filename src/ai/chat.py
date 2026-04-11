"""RAG chat — search notes for context, then query LLM."""

from __future__ import annotations

import logging

from src.config import get_config
from src.database import get_db
from src.models import ChatSource

logger = logging.getLogger("anvaya.ai.chat")


async def chat(message: str, context_note_id: str | None = None) -> dict:
    """RAG chat — search for relevant notes, build context, query LLM.

    Args:
        message: User's question or message.
        context_note_id: Optional note ID to prioritize as context.

    Returns:
        Dict with 'answer' (str) and 'sources' (list of ChatSource).
    """
    cfg = get_config()
    db = await get_db()

    # Gather context notes
    context_notes: list[dict] = []

    # If a specific note is given as context, include it first
    if context_note_id:
        rows = await db.execute_fetchall(
            "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
            (context_note_id,),
        )
        if rows:
            context_notes.append({
                "id": rows[0]["id"],
                "title": rows[0]["title"],
                "content": rows[0]["content"],
            })

    # Search for relevant notes using hybrid search
    try:
        from src.api.search import keyword_search, semantic_search
        from src.utils.vectors import reciprocal_rank_fusion
        import re

        # Sanitize query for FTS5 — strip special chars, keep words
        sanitized = re.sub(r'[^\w\s]', ' ', message).strip()
        # Take meaningful words only (skip short ones)
        words = [w for w in sanitized.split() if len(w) > 2]
        fts_query = " OR ".join(words[:8]) if words else sanitized

        kw_results = await keyword_search(fts_query, limit=10)
        sem_results = await semantic_search(message, limit=10)

        kw_ranked = [(nid, score) for nid, score, _ in kw_results]
        fused = reciprocal_rank_fusion(kw_ranked, sem_results)

        # Get top 5, excluding the context note if already included
        existing_ids = {n["id"] for n in context_notes}
        for nid, _score in fused[:5]:
            if nid in existing_ids:
                continue
            rows = await db.execute_fetchall(
                "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
                (nid,),
            )
            if rows:
                context_notes.append({
                    "id": rows[0]["id"],
                    "title": rows[0]["title"],
                    "content": rows[0]["content"],
                })
    except Exception as e:
        logger.warning("Search failed during chat: %s", e)

    # Build context string
    context_parts = []
    for i, note in enumerate(context_notes[:5], 1):
        content_preview = note["content"][:1000]
        context_parts.append(
            f"[Note {i}: {note['title']}]\n{content_preview}"
        )
    context_str = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant notes found."

    # Build messages
    system_prompt = """You are Anvaya, an AI assistant that helps users understand and work with their notes. 
Answer based on the user's notes provided as context. Be helpful, concise, and accurate.
When referencing information from notes, cite the source by mentioning the note title.
If the context doesn't contain relevant information, say so honestly."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Context from my notes:\n\n{context_str}\n\n---\n\nQuestion: {message}"},
    ]

    # Call LLM
    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {"model": model, "messages": messages, "temperature": 0.7, "max_tokens": 1500}

        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        answer = response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Chat LLM call failed: %s", e)
        raise RuntimeError(f"LLM call failed: {e}") from e

    # Build sources
    sources = [
        ChatSource(
            note_id=note["id"],
            title=note["title"],
            excerpt=note["content"][:150],
            relevance=1.0 - (i * 0.15),
        )
        for i, note in enumerate(context_notes[:5])
    ]

    return {
        "answer": answer,
        "sources": sources,
    }
