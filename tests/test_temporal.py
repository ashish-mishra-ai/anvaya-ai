"""Tests for Temporal Awareness (Iteration 3)."""
import pytest
from datetime import datetime, timedelta, timezone


def test_parse_last_week():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("What did I write last week?")
    assert date_from is not None
    assert date_to is not None
    # Should be a 7-day window ending before today
    now = datetime.now(timezone.utc)
    assert date_from < date_to or date_from == date_to


def test_parse_yesterday():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("yesterday's meeting notes")
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    assert date_from == yesterday
    assert date_to == yesterday


def test_parse_today():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("What did I add today?")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    assert date_from == today
    assert date_to == today


def test_parse_since_march():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("What changed since March?")
    assert date_from is not None
    assert "03-01" in date_from  # March 1st
    assert date_to is not None  # up to now


def test_parse_last_n_days():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("Show me notes from last 5 days")
    assert date_from is not None
    expected = (datetime.now(timezone.utc) - timedelta(days=5)).strftime("%Y-%m-%d")
    assert date_from == expected


def test_parse_no_temporal():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("What is our cloud strategy?")
    assert date_from is None
    assert date_to is None


def test_strip_temporal():
    from src.ai.temporal import strip_temporal_from_query
    assert strip_temporal_from_query("notes from last week about kubernetes") == "notes from about kubernetes"
    assert strip_temporal_from_query("What did I write yesterday?").strip() == "What did I write ?"
    assert "march" not in strip_temporal_from_query("meetings since March").lower()


def test_parse_this_month():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("Summary of this month")
    assert date_from is not None
    now = datetime.now(timezone.utc)
    assert date_from.endswith("-01")  # First of month
    assert date_to == now.strftime("%Y-%m-%d")


def test_parse_last_sprint():
    from src.ai.temporal import parse_temporal_expression
    date_from, date_to = parse_temporal_expression("What happened last sprint?")
    assert date_from is not None
    # Last sprint = last 14 days
    expected = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
    assert date_from == expected
