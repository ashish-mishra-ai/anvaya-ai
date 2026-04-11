"""Tests for optional JSONL observability."""

import json

import pytest


@pytest.fixture
def obs_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ANVAYA_OBSERVABILITY", "1")
    monkeypatch.setenv("ANVAYA_DATA_DIR", str(tmp_path))
    yield tmp_path
    for key in ("ANVAYA_OBSERVABILITY", "ANVAYA_DATA_DIR", "ANVAYA_OBSERVABILITY_PROVIDER"):
        monkeypatch.delenv(key, raising=False)


def test_trace_event_noop_when_disabled(tmp_path, monkeypatch):
    monkeypatch.delenv("ANVAYA_OBSERVABILITY", raising=False)
    monkeypatch.setenv("ANVAYA_DATA_DIR", str(tmp_path))
    from src.ai.observability import trace_event

    trace_event("test.event", {"x": 1})
    p = tmp_path / "data" / "observability" / "traces.jsonl"
    assert not p.exists()


def test_trace_event_writes_jsonl(obs_env):
    from src.ai.observability import emit_llm_span, emit_search_span, trace_event

    trace_event("custom", {"a": 1}, provider="pytest")
    emit_llm_span("m", 10, 42)
    emit_search_span("hello world", "hybrid", 3)

    path = obs_env / "data" / "observability" / "traces.jsonl"
    assert path.is_file()
    lines = path.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 3
    rec = json.loads(lines[0])
    assert rec["name"] == "custom"
    assert rec["provider"] == "pytest"
    assert rec["payload"] == {"a": 1}


def test_emit_search_truncates_long_query(obs_env):
    from src.ai.observability import emit_search_span

    long_q = "x" * 500
    emit_search_span(long_q, "hybrid", 1)
    path = obs_env / "data" / "observability" / "traces.jsonl"
    rec = json.loads(path.read_text(encoding="utf-8").strip())
    assert len(rec["payload"]["query"]) == 200
