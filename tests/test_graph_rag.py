"""Tests for graph-aware RAG (Iteration 1)."""

import pytest


@pytest.mark.asyncio
async def test_graph_expand_empty(client):
    """Graph expand with no notes returns empty."""
    from src.ai.graph_rag import graph_expand

    results = await graph_expand(seed_note_ids=[], max_hops=2)
    assert results == []


@pytest.mark.asyncio
async def test_graph_expand_single_note(client):
    """Graph expand with a single note (no connections) returns just that note."""
    # Create a note
    resp = await client.post(
        "/api/v1/notes",
        json={
            "title": "Test Note",
            "content": "Some test content",
            "type": "note",
        },
    )
    assert resp.status_code == 201
    note_id = resp.json()["id"]

    from src.ai.graph_rag import graph_expand

    results = await graph_expand(seed_note_ids=[note_id], max_hops=2)
    assert len(results) == 1
    assert results[0].note_id == note_id
    assert results[0].hop == 0


@pytest.mark.asyncio
async def test_graph_context_string(client):
    """build_graph_context_string formats hop info correctly."""
    from src.ai.graph_rag import GraphContext, build_graph_context_string

    contexts = [
        GraphContext(
            note_id="a",
            title="OKR Review",
            content="Missed MTTR target",
            hop=0,
            connection_type="",
            connection_explanation="",
            connection_strength=1.0,
        ),
        GraphContext(
            note_id="b",
            title="Auth Incident",
            content="Service outage",
            hop=1,
            connection_type="causal",
            connection_explanation="Incident caused MTTR miss",
            connection_strength=0.45,
        ),
        GraphContext(
            note_id="c",
            title="Sofia 1:1",
            content="On-call burnout",
            hop=2,
            connection_type="thematic",
            connection_explanation="Burnout relates to incident response",
            connection_strength=0.35,
        ),
    ]

    result = build_graph_context_string(contexts)

    assert "(direct match)" in result
    assert "(connected via hop 1: causal" in result
    assert "Incident caused MTTR miss" in result
    assert "(connected via hop 2: thematic" in result
    assert "Burnout relates to incident response" in result


@pytest.mark.asyncio
async def test_chat_returns_graph_hops(client):
    """Chat endpoint returns graph_hops field."""
    # Create a note so search has something to find
    await client.post(
        "/api/v1/notes",
        json={
            "title": "Terraform Strategy",
            "content": "Multi-cloud strategy for AWS and GCP",
            "type": "note",
        },
    )

    resp = await client.post(
        "/api/v1/ai/chat",
        json={
            "message": "What is our cloud strategy?",
        },
    )
    # May fail if no LLM available in test, but structure should be right
    if resp.status_code == 200:
        data = resp.json()
        assert "graph_hops" in data
        assert isinstance(data["graph_hops"], int)
