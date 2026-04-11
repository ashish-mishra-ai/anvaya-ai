"""Tests for the compounding intelligence module."""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from src.ai.compound import should_compound, MIN_ANSWER_LENGTH, MIN_SOURCES


class FakeSource:
    def __init__(self, note_id: str, title: str, relevance: float = 0.8):
        self.note_id = note_id
        self.title = title
        self.relevance = relevance


class TestShouldCompound:
    """Test the quality gate for compounding."""

    def test_compounds_good_synthesis(self):
        """Multi-source, graph-traversed, substantive answer should compound."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(3)]
        assert should_compound("why did MTTR increase?", answer, sources, graph_hops=2) is True

    def test_rejects_short_answer(self):
        """Short answers shouldn't compound."""
        sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(3)]
        assert should_compound("why?", "Because yes.", sources, graph_hops=2) is False

    def test_rejects_single_source(self):
        """Single-source answers aren't cross-cutting."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        sources = [FakeSource("n1", "Note 1")]
        assert should_compound("tell me about X", answer, sources, graph_hops=1) is False

    def test_rejects_no_graph_no_synthesis(self):
        """Without graph hops, needs a synthesis question."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(3)]
        # "tell me about X" is not a synthesis question
        assert should_compound("tell me about X", answer, sources, graph_hops=0) is False

    def test_allows_no_graph_if_synthesis_question(self):
        """Even without graph hops, synthesis questions are worth compounding."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(3)]
        assert should_compound("why did the incident lead to the reorg?", answer, sources, graph_hops=0) is True

    def test_synthesis_indicators(self):
        """Various synthesis question patterns should pass."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(2)]
        
        synthesis_questions = [
            "how does the IDP relate to team velocity?",
            "compare the two approaches",
            "what's the relationship between incidents and burnout?",
            "summarize the last sprint decisions",
            "what are the implications of switching to Dagster?",
            "what pattern do you see in the alert data?",
        ]
        for q in synthesis_questions:
            assert should_compound(q, answer, sources, graph_hops=0) is True, f"Should compound: {q}"

    def test_empty_sources(self):
        """No sources means no compounding."""
        answer = "x" * (MIN_ANSWER_LENGTH + 50)
        assert should_compound("why?", answer, [], graph_hops=2) is False


@pytest.mark.asyncio
async def test_compound_answer_creates_note(tmp_path, monkeypatch):
    """Integration test: compound_answer stores a note in the DB."""
    import aiosqlite
    from src import database as db_mod

    db_path = tmp_path / "test.db"
    conn = await aiosqlite.connect(str(db_path))
    conn.row_factory = aiosqlite.Row

    # Create minimal schema
    await conn.executescript("""
        CREATE TABLE notes (
            id TEXT PRIMARY KEY, type TEXT, title TEXT, content TEXT,
            folder_id TEXT, is_favorite INTEGER DEFAULT 0,
            memory_tier TEXT DEFAULT 'sensory', activation REAL DEFAULT 0.5,
            access_count INTEGER DEFAULT 0, last_accessed TEXT,
            created_at TEXT, updated_at TEXT, deleted_at TEXT
        );
        CREATE TABLE tags (id TEXT PRIMARY KEY, name TEXT UNIQUE, color TEXT, is_auto INTEGER DEFAULT 0, decay_rate REAL DEFAULT 0.02);
        CREATE TABLE note_tags (note_id TEXT, tag_id TEXT, confidence REAL, source TEXT, PRIMARY KEY(note_id, tag_id));
        CREATE TABLE connections (
            id TEXT PRIMARY KEY, source_note_id TEXT, target_note_id TEXT,
            type TEXT, strength REAL, explanation TEXT, created_at TEXT
        );
        CREATE TABLE embeddings (
            id TEXT PRIMARY KEY, note_id TEXT, chunk_index INTEGER,
            vector BLOB, model TEXT, created_at TEXT
        );
    """)
    await conn.commit()

    # Mock get_db
    async def mock_get_db():
        return conn

    monkeypatch.setattr(db_mod, "get_db", mock_get_db)
    # Also mock in the compound module
    import src.ai.compound as compound_mod
    original_get_db = None
    try:
        from src.database import get_db as real_get_db
    except Exception:
        pass

    monkeypatch.setattr("src.database.get_db", mock_get_db)

    sources = [
        FakeSource("note-1", "Sprint Retro Q1", 0.9),
        FakeSource("note-2", "Incident Post-Mortem", 0.7),
        FakeSource("note-3", "Team Health Survey", 0.5),
    ]

    answer = (
        "The MTTR increase correlates with Sofia's burnout period. "
        "The sprint retro identified on-call fatigue as a factor, which connects "
        "to the incident post-mortem finding that response times degraded. "
        "The team health survey confirms morale dipped during this period. "
        "This chain suggests a systemic issue rather than individual performance."
    ) + " " * 100  # Pad to meet length requirement

    from src.ai.compound import compound_answer

    result = await compound_answer(
        question="Why did MTTR increase last quarter?",
        answer=answer,
        sources=sources,
        graph_hops=2,
    )

    assert result is not None
    assert result["title"].startswith("Insight:")
    assert result["source_count"] == 3
    assert result["graph_hops"] == 2

    # Verify note was created
    rows = await conn.execute_fetchall("SELECT * FROM notes WHERE type = 'note'")
    assert len(rows) == 1
    assert "Insight:" in rows[0]["title"]
    assert rows[0]["memory_tier"] == "semantic"

    # Verify connections were created
    conns = await conn.execute_fetchall("SELECT * FROM connections")
    assert len(conns) == 3  # One per source

    # Verify tag was created
    tags = await conn.execute_fetchall("SELECT * FROM tags WHERE name = 'insight'")
    assert len(tags) == 1

    await conn.close()


@pytest.mark.asyncio
async def test_compound_deduplication(tmp_path, monkeypatch):
    """Don't compound the same question twice."""
    import aiosqlite
    from src import database as db_mod

    db_path = tmp_path / "test.db"
    conn = await aiosqlite.connect(str(db_path))
    conn.row_factory = aiosqlite.Row

    await conn.executescript("""
        CREATE TABLE notes (
            id TEXT PRIMARY KEY, type TEXT, title TEXT, content TEXT,
            folder_id TEXT, is_favorite INTEGER DEFAULT 0,
            memory_tier TEXT DEFAULT 'sensory', activation REAL DEFAULT 0.5,
            access_count INTEGER DEFAULT 0, last_accessed TEXT,
            created_at TEXT, updated_at TEXT, deleted_at TEXT
        );
        CREATE TABLE tags (id TEXT PRIMARY KEY, name TEXT UNIQUE, color TEXT, is_auto INTEGER DEFAULT 0, decay_rate REAL DEFAULT 0.02);
        CREATE TABLE note_tags (note_id TEXT, tag_id TEXT, confidence REAL, source TEXT, PRIMARY KEY(note_id, tag_id));
        CREATE TABLE connections (
            id TEXT PRIMARY KEY, source_note_id TEXT, target_note_id TEXT,
            type TEXT, strength REAL, explanation TEXT, created_at TEXT
        );
        CREATE TABLE embeddings (
            id TEXT PRIMARY KEY, note_id TEXT, chunk_index INTEGER,
            vector BLOB, model TEXT, created_at TEXT
        );
    """)
    await conn.commit()

    async def mock_get_db():
        return conn

    monkeypatch.setattr("src.database.get_db", mock_get_db)

    sources = [FakeSource(f"n{i}", f"Note {i}") for i in range(3)]
    answer = "Long synthesis answer. " * 20

    from src.ai.compound import compound_answer

    # First call should succeed
    r1 = await compound_answer("Why did MTTR increase?", answer, sources, graph_hops=2)
    assert r1 is not None

    # Second call with same question should be deduplicated
    r2 = await compound_answer("Why did MTTR increase?", answer, sources, graph_hops=2)
    assert r2 is None

    await conn.close()
