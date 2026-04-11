"""Unit tests for AI modules — no LLM calls, testing logic only."""

import pytest

# ── Graph RAG ──


def test_graph_context_direct_match():
    """Direct match has hop=0 and no connection info."""
    from src.ai.graph_rag import GraphContext, build_graph_context_string

    ctx = GraphContext(
        note_id="a",
        title="Test",
        content="Content here",
        hop=0,
        connection_strength=1.0,
    )
    result = build_graph_context_string([ctx])
    assert "(direct match)" in result
    assert "Test" in result


def test_graph_context_multi_hop():
    """Multi-hop context includes connection explanations."""
    from src.ai.graph_rag import GraphContext, build_graph_context_string

    contexts = [
        GraphContext(note_id="a", title="Root", content="X", hop=0, connection_strength=1.0),
        GraphContext(
            note_id="b",
            title="Child",
            content="Y",
            hop=1,
            connection_type="causal",
            connection_explanation="A caused B",
            connection_strength=0.5,
        ),
    ]
    result = build_graph_context_string(contexts)
    assert "hop 1" in result
    assert "A caused B" in result
    assert "causal" in result


def test_graph_context_empty():
    """Empty contexts returns fallback message."""
    from src.ai.graph_rag import build_graph_context_string

    assert "No relevant notes" in build_graph_context_string([])


# ── Temporal ──


def test_temporal_parse_in_month():
    """Parse 'in March' as full month range."""
    from src.ai.temporal import parse_temporal_expression

    d_from, d_to = parse_temporal_expression("What did I discuss in March?")
    assert d_from is not None
    assert d_from.endswith("-03-01")
    assert d_to.endswith(("-03-31", "-03-30"))


def test_temporal_parse_before():
    """Parse 'before March 15' as open-ended."""
    from src.ai.temporal import parse_temporal_expression

    d_from, d_to = parse_temporal_expression("Notes before March 15")
    assert d_from is None  # No start bound
    assert d_to is not None


def test_temporal_parse_last_month():
    """Parse 'last month' correctly."""
    from src.ai.temporal import parse_temporal_expression

    d_from, d_to = parse_temporal_expression("Summary from last month")
    assert d_from is not None
    assert d_to is not None
    # Start should be 1st of previous month
    assert d_from.endswith("-01")


def test_temporal_no_false_positive():
    """Non-temporal queries should return None."""
    from src.ai.temporal import parse_temporal_expression

    for query in [
        "What is MTTR?",
        "How to deploy Kubernetes?",
        "Sofia's concerns about the team",
        "Architecture decision records",
    ]:
        d_from, d_to = parse_temporal_expression(query)
        assert d_from is None, f"False positive d_from on: {query}"
        assert d_to is None, f"False positive d_to on: {query}"


def test_temporal_strip_preserves_content():
    """Stripping temporal doesn't destroy the meaningful query."""
    from src.ai.temporal import strip_temporal_from_query

    result = strip_temporal_from_query("meetings about kubernetes since March")
    assert "kubernetes" in result.lower()
    assert "meetings" in result.lower()


# ── Entity Extraction ──


def test_heuristic_extract_people():
    """Heuristic extracts capitalized multi-word names as people."""
    from src.ai.entities import _heuristic_extract

    entities = _heuristic_extract("Report", "Alex Chen mentioned the deployment issue.")
    names = [e["name"] for e in entities if e["type"] == "person"]
    assert any("Alex Chen" in n for n in names)


def test_heuristic_extract_tech():
    """Heuristic extracts technology names."""
    from src.ai.entities import _heuristic_extract

    entities = _heuristic_extract("Stack", "Using Kubernetes and PostgreSQL with Docker")
    tech_names = [e["name"].lower() for e in entities if e["type"] == "technology"]
    assert "kubernetes" in tech_names or "postgresql" in tech_names or "docker" in tech_names


def test_heuristic_extract_metrics():
    """Heuristic extracts metric abbreviations."""
    from src.ai.entities import _heuristic_extract

    entities = _heuristic_extract("Review", "MTTR was 42 min, P1 count was 3, check OKR status")
    metric_names = [e["name"] for e in entities if e["type"] == "metric"]
    assert "MTTR" in metric_names


def test_heuristic_dedup():
    """Heuristic doesn't return duplicate entities."""
    from src.ai.entities import _heuristic_extract

    entities = _heuristic_extract("Test", "Kubernetes Kubernetes Kubernetes")
    names = [e["name"] for e in entities]
    assert len(names) == len(set(n.lower() for n in names))


# ── Memory ──


def test_classify_tier_types():
    """All note types get correct initial tiers."""
    from src.ai.memory import classify_tier

    assert classify_tier("note") == "sensory"
    assert classify_tier("idea") == "sensory"
    assert classify_tier("meeting") == "episodic"
    assert classify_tier("decision") == "semantic"
    assert classify_tier("research") == "episodic"
    assert classify_tier("journal") == "episodic"
    assert classify_tier("unknown_type") == "sensory"  # default


def test_classify_tier_favorite_override():
    """Favorites always get semantic tier."""
    from src.ai.memory import classify_tier

    assert classify_tier("note", is_favorite=True) == "semantic"
    assert classify_tier("idea", is_favorite=True) == "semantic"


def test_tier_config_decay_rates():
    """Verify tier decay rates are set correctly."""
    from src.ai.memory import TIER_CONFIG

    assert TIER_CONFIG["sensory"]["decay_rate"] > 0
    assert TIER_CONFIG["episodic"]["decay_rate"] > 0
    assert TIER_CONFIG["semantic"]["decay_rate"] == 0
    assert TIER_CONFIG["procedural"]["decay_rate"] == 0


# ── Communities ──


@pytest.mark.asyncio
async def test_community_label_propagation(client):
    """Label propagation finds correct clusters."""
    import uuid

    from src.database import get_db

    db = await get_db()
    now = "2026-04-11 00:00:00"

    # Create two clusters: {A,B,C} and {D,E}
    ids = [str(uuid.uuid4()) for _ in range(5)]
    for i, nid in enumerate(ids):
        await db.execute(
            "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, ?, 'x', ?, ?)",
            (nid, f"Node{i}", now, now),
        )
    # Cluster 1: A-B, B-C, A-C (dense)
    for s, t in [(0, 1), (1, 2), (0, 2)]:
        await db.execute(
            "INSERT INTO connections (id, source_note_id, target_note_id, strength, type) VALUES (?, ?, ?, 0.6, 'thematic')",
            (str(uuid.uuid4()), ids[s], ids[t]),
        )
    # Cluster 2: D-E
    await db.execute(
        "INSERT INTO connections (id, source_note_id, target_note_id, strength, type) VALUES (?, ?, ?, 0.5, 'thematic')",
        (str(uuid.uuid4()), ids[3], ids[4]),
    )
    await db.commit()

    from src.ai.communities import detect_communities

    communities = await detect_communities()

    assert len(communities) == 2
    sizes = sorted([c["note_count"] for c in communities], reverse=True)
    assert sizes == [3, 2]


# ── Proactive Insights ──


@pytest.mark.asyncio
async def test_proactive_overdue_actions(client):
    """Proactive engine detects overdue action items."""
    import uuid

    from src.database import get_db

    db = await get_db()
    now = "2026-04-11 00:00:00"

    nid = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, 'Tasks', 'x', ?, ?)",
        (nid, now, now),
    )
    await db.execute(
        "INSERT INTO action_items (id, note_id, text, due_date, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), nid, "Fix the bug", "2025-12-01", "todo", now),
    )
    await db.commit()

    from src.ai.proactive import generate_insights

    insights = await generate_insights()

    overdue = [i for i in insights if i["type"] == "stale_commitment"]
    assert len(overdue) >= 1
    assert "Fix the bug" in overdue[0]["title"]


@pytest.mark.asyncio
async def test_proactive_orphan_notes(client):
    """Proactive engine detects orphan notes."""
    await client.post("/api/v1/notes", json={"title": "Lonely Orphan", "content": "All alone"})

    from src.ai.proactive import generate_insights

    insights = await generate_insights()

    orphans = [i for i in insights if i["type"] == "orphan_note"]
    assert len(orphans) >= 1
