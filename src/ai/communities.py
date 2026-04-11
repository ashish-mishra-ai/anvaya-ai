"""Community Detection — cluster notes into thematic groups using the connection graph.

Uses the Louvain algorithm on the note connection graph to find
communities (clusters of densely connected notes). Generates
AI summaries for each community.
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from datetime import UTC, datetime

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.communities")


async def detect_communities(min_strength: float = 0.25) -> list[dict]:
    """Detect communities in the note connection graph using a simple
    label propagation algorithm (no external deps needed).

    Returns list of communities:
    [{id, label, notes: [{id, title}], summary, created_at}]
    """
    db = await get_db()

    # Build adjacency list from connections
    edges = await db.execute_fetchall(
        """SELECT source_note_id, target_note_id, strength
           FROM connections WHERE strength >= ?""",
        (min_strength,),
    )

    if not edges:
        return []

    # Build graph
    graph: dict[str, dict[str, float]] = defaultdict(dict)
    all_nodes: set[str] = set()
    for e in edges:
        src, tgt, s = e["source_note_id"], e["target_note_id"], e["strength"]
        graph[src][tgt] = s
        graph[tgt][src] = s
        all_nodes.add(src)
        all_nodes.add(tgt)

    # Label propagation community detection
    # Each node starts with its own label, then adopts the most common
    # neighbor label, weighted by edge strength
    labels: dict[str, str] = {n: n for n in all_nodes}
    changed = True
    max_iterations = 20
    iteration = 0

    while changed and iteration < max_iterations:
        changed = False
        iteration += 1
        for node in all_nodes:
            if node not in graph:
                continue

            # Count weighted label votes from neighbors
            label_weights: dict[str, float] = defaultdict(float)
            for neighbor, weight in graph[node].items():
                label_weights[labels[neighbor]] += weight

            if label_weights:
                best_label = max(label_weights, key=label_weights.get)  # type: ignore
                if labels[node] != best_label:
                    labels[node] = best_label
                    changed = True

    # Group nodes by community label
    communities: dict[str, list[str]] = defaultdict(list)
    for node, label in labels.items():
        communities[label].append(node)

    # Filter out single-node communities
    multi_communities = {k: v for k, v in communities.items() if len(v) >= 2}

    if not multi_communities:
        return []

    # Fetch note details
    results = []
    for i, (_label, note_ids) in enumerate(sorted(multi_communities.items(), key=lambda x: len(x[1]), reverse=True)):
        placeholders = ",".join("?" * len(note_ids))
        note_rows = await db.execute_fetchall(
            f"SELECT id, title, type FROM notes WHERE id IN ({placeholders}) AND deleted_at IS NULL",
            note_ids,
        )

        notes = [{"id": r["id"], "title": r["title"], "type": r["type"]} for r in note_rows]

        # Get connection explanations within this community
        intra_edges = await db.execute_fetchall(
            f"""SELECT explanation, type FROM connections
                WHERE source_note_id IN ({placeholders})
                  AND target_note_id IN ({placeholders})
                  AND explanation IS NOT NULL AND explanation != ''""",
            note_ids + note_ids,
        )
        explanations = [e["explanation"] for e in intra_edges if e["explanation"]]

        results.append(
            {
                "id": str(uuid.uuid4()),
                "index": i + 1,
                "label": f"Community {i + 1}",
                "note_count": len(notes),
                "notes": notes,
                "connection_explanations": explanations[:5],
                "detected_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    logger.info("Detected %d communities from %d notes", len(results), len(all_nodes))
    return results


async def summarize_community(community: dict) -> str:
    """Generate AI summary for a community."""
    cfg = get_config()
    db = await get_db()

    # Get full content of community notes
    note_ids = [n["id"] for n in community.get("notes", [])]
    if not note_ids:
        return "Empty community"

    placeholders = ",".join("?" * len(note_ids))
    rows = await db.execute_fetchall(
        f"SELECT title, content FROM notes WHERE id IN ({placeholders})",
        note_ids,
    )

    notes_text = "\n\n".join(f"**{r['title']}**: {(r['content'] or '')[:500]}" for r in rows)

    explanations = community.get("connection_explanations", [])
    connections_text = (
        "\n".join(f"- {e}" for e in explanations) if explanations else "No connection explanations available."
    )

    prompt = f"""These notes form a thematic cluster in a knowledge graph. Summarize the cluster theme in 2-3 sentences.

Notes in this cluster:
{notes_text}

Connections between them:
{connections_text}

Summarize: What is the common theme? What insights emerge from seeing these notes together?"""

    try:
        from litellm import acompletion

        model = cfg.ai.model if "/" in cfg.ai.model else f"{cfg.ai.provider}/{cfg.ai.model}"
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You summarize note clusters concisely."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.5,
            "max_tokens": 200,
        }
        if cfg.ai.provider == "ollama":
            kwargs["api_base"] = cfg.ai.api_base
        elif cfg.ai.api_key:
            kwargs["api_key"] = cfg.ai.api_key

        response = await acompletion(**kwargs)
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.warning("Community summarization failed: %s", e)
        titles = [n["title"] for n in community.get("notes", [])]
        return f"Cluster of related notes: {', '.join(titles)}"
