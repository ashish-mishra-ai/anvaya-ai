"""RAG chat — search notes for context, traverse knowledge graph, then query LLM."""

from __future__ import annotations

import logging

from src.config import get_config
from src.database import get_db
from src.models import ChatSource

logger = logging.getLogger("anvaya.ai.chat")


async def chat(message: str, context_note_id: str | None = None) -> dict:
    """Graph-aware RAG chat — search + graph traversal + LLM.

    1. Hybrid search (FTS5 + semantic) finds initial relevant notes
    2. Graph expansion follows connections 2 hops deep
    3. LLM gets rich context with connection explanations

    Args:
        message: User's question or message.
        context_note_id: Optional note ID to prioritize as context.

    Returns:
        Dict with 'answer' (str), 'sources' (list of ChatSource),
        and 'graph_hops' (int) indicating how many hops were used.
    """
    cfg = get_config()
    db = await get_db()

    # Phase 1: Parse temporal expressions
    date_from, date_to = None, None
    search_query = message
    try:
        from src.ai.temporal import parse_temporal_expression, strip_temporal_from_query

        date_from, date_to = parse_temporal_expression(message)
        if date_from or date_to:
            search_query = strip_temporal_from_query(message)
            logger.info("Temporal filter: %s to %s (query: %s)", date_from, date_to, search_query)
    except Exception as e:
        logger.warning("Temporal parsing failed: %s", e)

    # Phase 2: Gather seed notes via hybrid search
    seed_note_ids: list[str] = []

    # If a specific note is given as context, include it first
    if context_note_id:
        rows = await db.execute_fetchall(
            "SELECT id FROM notes WHERE id = ? AND deleted_at IS NULL",
            (context_note_id,),
        )
        if rows:
            seed_note_ids.append(rows[0]["id"])

    retrieval_confidence = 0.0
    crag_expanded = False
    low_confidence = False
    max_hops = 2
    max_total = 8

    # Hybrid search (FTS5 + dense + RRF + FlashRank) for seed notes
    try:
        from src.ai.crag import max_retrieval_confidence, should_expand_graph
        from src.ai.hybrid_search import hybrid_search_pipeline

        ordered_rows, _ = await hybrid_search_pipeline(search_query, limit=12, rerank=True)
        retrieval_confidence = max_retrieval_confidence(ordered_rows)
        if should_expand_graph(retrieval_confidence):
            max_hops = 3
            max_total = 12
            crag_expanded = True
            logger.info("CRAG: expanding graph (retrieval confidence %.3f)", retrieval_confidence)

        if retrieval_confidence < 0.25:
            low_confidence = True

        existing_ids = set(seed_note_ids)
        for row in ordered_rows[:8]:
            nid = row["note_id"]
            if nid not in existing_ids:
                seed_note_ids.append(nid)
                existing_ids.add(nid)

        if date_from or date_to:
            filtered = []
            for nid in seed_note_ids:
                rows = await db.execute_fetchall("SELECT created_at FROM notes WHERE id = ?", (nid,))
                if rows:
                    created = rows[0]["created_at"][:10]
                    if date_from and created < date_from:
                        continue
                    if date_to and created > date_to:
                        continue
                filtered.append(nid)
            if filtered:
                seed_note_ids = filtered

    except Exception as e:
        logger.warning("Search failed during chat: %s", e)

    # Phase 2: Graph expansion — follow connections (depth may increase under CRAG)
    graph_contexts = []
    max_hops_used = 0

    try:
        from src.ai.graph_rag import build_graph_context_string, graph_expand

        graph_contexts = await graph_expand(
            seed_note_ids=seed_note_ids,
            max_hops=max_hops,
            min_strength=0.25,
            max_total=max_total,
        )

        max_hops_used = max((ctx.hop for ctx in graph_contexts), default=0)

        if max_hops_used > 0:
            logger.info(
                "Graph RAG expanded %d seed notes to %d total (max %d hops)",
                len(seed_note_ids),
                len(graph_contexts),
                max_hops_used,
            )

        context_str = build_graph_context_string(graph_contexts)

    except Exception as e:
        logger.warning("Graph expansion failed, falling back to flat context: %s", e)
        # Fallback: just use search results directly
        context_parts = []
        for nid in seed_note_ids[:5]:
            rows = await db.execute_fetchall(
                "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
                (nid,),
            )
            if rows:
                content_preview = (rows[0]["content"] or "")[:1000]
                context_parts.append(f"[Note: {rows[0]['title']}]\n{content_preview}")
        context_str = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant notes found."

    # Phase 4: Build prompt with graph-aware context
    temporal_hint = ""
    if date_from or date_to:
        temporal_hint = "\nNote: The user is asking about a specific time period"
        if date_from:
            temporal_hint += f" (from {date_from})"
        if date_to:
            temporal_hint += f" (to {date_to})"
        temporal_hint += ". Focus on information from that period.\n"

    conf_hint = ""
    if low_confidence:
        conf_hint = (
            "\nThe retrieved note matches are uncertain — say so briefly if you cannot ground "
            "the answer in the provided context.\n"
        )

    system_prompt = f"""You are Anvaya, an AI second brain assistant that helps users understand their notes and discover hidden connections.{temporal_hint}{conf_hint}

You have access to the user's notes along with their knowledge graph connections. Notes may be:
- Direct matches (found by search)
- Connected notes (discovered by traversing the knowledge graph — pay attention to WHY they're connected)

When answering:
1. Synthesize insights across multiple notes, especially connected ones
2. Highlight non-obvious connections the user might not have seen
3. Cite specific notes by title when referencing information
4. If graph connections reveal a chain of reasoning (A→B→C), explain the chain
5. Be concise but thorough — this is a thinking tool, not a chatbot"""

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"Context from my notes and knowledge graph:\n\n{context_str}\n\n---\n\nQuestion: {message}",
        },
    ]

    # Phase 4: Call LLM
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

    # Build sources with graph hop info
    sources = []
    for i, ctx in enumerate(graph_contexts[:8]):
        relevance = 1.0 - (ctx.hop * 0.2) - (i * 0.05)
        sources.append(
            ChatSource(
                note_id=ctx.note_id,
                title=ctx.title,
                excerpt=ctx.content[:150],
                relevance=max(0.1, relevance),
            )
        )

    # Fallback if no graph contexts (shouldn't happen but be safe)
    if not sources and seed_note_ids:
        for nid in seed_note_ids[:5]:
            rows = await db.execute_fetchall(
                "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
                (nid,),
            )
            if rows:
                sources.append(
                    ChatSource(
                        note_id=rows[0]["id"],
                        title=rows[0]["title"],
                        excerpt=(rows[0]["content"] or "")[:150],
                        relevance=0.5,
                    )
                )

    # Phase 5: Compound — store good syntheses as insight notes
    compounded = None
    try:
        from src.ai.compound import compound_answer

        compounded = await compound_answer(
            question=message,
            answer=answer,
            sources=sources,
            graph_hops=max_hops_used,
        )
        if compounded:
            logger.info(
                "Compounded insight '%s' from %d sources",
                compounded["title"][:50],
                compounded["source_count"],
            )
    except Exception as e:
        logger.warning("Compounding failed (non-fatal): %s", e)

    return {
        "answer": answer,
        "sources": sources,
        "graph_hops": max_hops_used,
        "compounded": compounded,
        "retrieval_confidence": retrieval_confidence,
        "low_confidence": low_confidence,
        "crag_expanded": crag_expanded,
    }
