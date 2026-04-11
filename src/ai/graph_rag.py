"""Graph-aware RAG — traverse the knowledge graph to find multi-hop context.

Instead of just finding similar notes (single-hop), this module follows
the connection graph 2-3 hops to discover related notes that keyword
and semantic search would miss.

Example: "Why did we miss MTTR?" →
  search finds OKR Review →
  graph hop 1: Auth Incident (causal) →
  graph hop 2: Sofia burnout (thematic) →
  result: 3 connected notes with explanations of WHY they're linked.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from src.database import get_db

logger = logging.getLogger("anvaya.ai.graph_rag")


@dataclass
class GraphContext:
    """A note discovered via graph traversal with path info."""

    note_id: str
    title: str
    content: str
    hop: int  # 0 = direct search hit, 1 = first hop, 2 = second hop
    connection_type: str = ""  # causal, thematic, reference, etc.
    connection_explanation: str = ""  # AI-generated explanation
    connection_strength: float = 0.0
    path: list[str] = field(default_factory=list)  # note_ids in the path


async def graph_expand(
    seed_note_ids: list[str],
    max_hops: int = 2,
    min_strength: float = 0.25,
    max_total: int = 10,
) -> list[GraphContext]:
    """Expand seed notes through the knowledge graph.

    Starting from seed_note_ids (search results), traverse connections
    up to max_hops away to discover related notes.

    Args:
        seed_note_ids: Initial note IDs from search.
        max_hops: Maximum graph traversal depth (default 2).
        min_strength: Minimum connection strength to follow (default 0.25).
        max_total: Maximum total notes to return (default 10).

    Returns:
        List of GraphContext objects, ordered by relevance (hop + strength).
    """
    db = await get_db()

    visited: set[str] = set()
    results: list[GraphContext] = []

    # Queue: (note_id, hop_level, connection_type, explanation, strength, path)
    queue: list[tuple[str, int, str, str, float, list[str]]] = []

    # Seed notes are hop 0
    for nid in seed_note_ids:
        queue.append((nid, 0, "", "", 1.0, []))
        visited.add(nid)

    while queue and len(results) < max_total:
        nid, hop, conn_type, conn_expl, strength, path = queue.pop(0)

        # Fetch note details
        rows = await db.execute_fetchall(
            "SELECT id, title, content FROM notes WHERE id = ? AND deleted_at IS NULL",
            (nid,),
        )
        if not rows:
            continue

        results.append(
            GraphContext(
                note_id=rows[0]["id"],
                title=rows[0]["title"],
                content=rows[0]["content"] or "",
                hop=hop,
                connection_type=conn_type,
                connection_explanation=conn_expl,
                connection_strength=strength,
                path=path,
            )
        )

        # Don't expand beyond max_hops
        if hop >= max_hops:
            continue

        # Find connected notes (both directions)
        edges = await db.execute_fetchall(
            """SELECT target_note_id as neighbor, type, explanation, strength
               FROM connections
               WHERE source_note_id = ? AND strength >= ?
               UNION
               SELECT source_note_id as neighbor, type, explanation, strength
               FROM connections
               WHERE target_note_id = ? AND strength >= ?
               ORDER BY strength DESC""",
            (nid, min_strength, nid, min_strength),
        )

        for edge in edges:
            neighbor_id = edge["neighbor"]
            if neighbor_id in visited:
                continue
            visited.add(neighbor_id)

            new_path = path + [nid]
            queue.append(
                (
                    neighbor_id,
                    hop + 1,
                    edge["type"] or "semantic",
                    edge["explanation"] or "",
                    edge["strength"],
                    new_path,
                )
            )

    # Sort: hop 0 first, then by strength within each hop
    results.sort(key=lambda r: (r.hop, -r.connection_strength))

    return results[:max_total]


def build_graph_context_string(contexts: list[GraphContext]) -> str:
    """Build a rich context string with graph traversal information.

    Includes connection explanations so the LLM understands WHY
    these notes are related, not just THAT they are.
    """
    parts = []
    for i, ctx in enumerate(contexts, 1):
        content_preview = ctx.content[:1000]

        if ctx.hop == 0:
            header = f"[Note {i}: {ctx.title}] (direct match)"
        else:
            hop_label = f"hop {ctx.hop}"
            conn_info = f"{ctx.connection_type}"
            if ctx.connection_explanation:
                conn_info += f" — {ctx.connection_explanation}"
            header = f"[Note {i}: {ctx.title}] (connected via {hop_label}: {conn_info})"

        parts.append(f"{header}\n{content_preview}")

    return "\n\n---\n\n".join(parts) if parts else "No relevant notes found."
