"""Temporal awareness — parse time expressions and add date filters to search/chat.

Enables queries like:
- "What did I write last week?"
- "Notes since March 15"
- "Yesterday's meetings"
- "What changed this month?"
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta

logger = logging.getLogger("anvaya.ai.temporal")


def parse_temporal_expression(text: str) -> tuple[str | None, str | None]:
    """Parse temporal expressions from a query string.

    Returns (date_from, date_to) as ISO format strings, or None if not found.
    Both are inclusive.
    """
    now = datetime.now(UTC)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    text_lower = text.lower()

    # "today"
    if re.search(r"\btoday\b", text_lower):
        return today.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "yesterday"
    if re.search(r"\byesterday\b", text_lower):
        yesterday = today - timedelta(days=1)
        return yesterday.strftime("%Y-%m-%d"), yesterday.strftime("%Y-%m-%d")

    # "this week" / "this past week"
    if re.search(r"\bthis\s+(past\s+)?week\b", text_lower):
        start = today - timedelta(days=today.weekday())  # Monday
        return start.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "last week"
    if re.search(r"\blast\s+week\b", text_lower):
        start = today - timedelta(days=today.weekday() + 7)
        end = start + timedelta(days=6)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    # "last N days"
    m = re.search(r"\blast\s+(\d+)\s+days?\b", text_lower)
    if m:
        days = int(m.group(1))
        return (today - timedelta(days=days)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "this month"
    if re.search(r"\bthis\s+month\b", text_lower):
        return today.replace(day=1).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "last month"
    if re.search(r"\blast\s+month\b", text_lower):
        first_this_month = today.replace(day=1)
        last_month_end = first_this_month - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        return last_month_start.strftime("%Y-%m-%d"), last_month_end.strftime("%Y-%m-%d")

    # "since <date>" / "after <date>"
    m = re.search(r"\b(?:since|after|from)\s+(\w+\s+\d{1,2}(?:,?\s+\d{4})?)\b", text_lower)
    if m:
        parsed = _parse_date_string(m.group(1), now)
        if parsed:
            return parsed.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "since <month>" (e.g. "since March")
    m = re.search(
        r"\b(?:since|after|from)\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b",
        text_lower,
    )
    if m:
        parsed = _parse_month(m.group(1), now)
        if parsed:
            return parsed.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    # "before <date>"
    m = re.search(r"\bbefore\s+(\w+\s+\d{1,2}(?:,?\s+\d{4})?)\b", text_lower)
    if m:
        parsed = _parse_date_string(m.group(1), now)
        if parsed:
            return None, parsed.strftime("%Y-%m-%d")

    # "in <month>" (e.g. "in March")
    m = re.search(
        r"\bin\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b",
        text_lower,
    )
    if m:
        start = _parse_month(m.group(1), now)
        if start:
            # End of that month
            if start.month == 12:
                end = start.replace(year=start.year + 1, month=1) - timedelta(days=1)
            else:
                end = start.replace(month=start.month + 1) - timedelta(days=1)
            return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    # "last sprint" / "last retro" — approximate as last 2 weeks
    if re.search(r"\blast\s+sprint\b", text_lower):
        return (today - timedelta(days=14)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")

    return None, None


def _parse_date_string(date_str: str, now: datetime) -> datetime | None:
    """Parse a date string like 'March 15' or 'March 15, 2026'."""
    for fmt in ["%B %d, %Y", "%B %d %Y", "%B %d"]:
        try:
            parsed = datetime.strptime(date_str.strip(), fmt)
            if parsed.year == 1900:  # No year given
                parsed = parsed.replace(year=now.year)
            return parsed.replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def _parse_month(month_str: str, now: datetime) -> datetime | None:
    """Parse a month name to first day of that month."""
    months = {
        "january": 1,
        "february": 2,
        "march": 3,
        "april": 4,
        "may": 5,
        "june": 6,
        "july": 7,
        "august": 8,
        "september": 9,
        "october": 10,
        "november": 11,
        "december": 12,
    }
    month_num = months.get(month_str.lower())
    if month_num:
        year = now.year if month_num <= now.month else now.year - 1
        return datetime(year, month_num, 1, tzinfo=UTC)
    return None


def strip_temporal_from_query(text: str) -> str:
    """Remove temporal expressions from query so they don't pollute search."""
    patterns = [
        r"\b(?:from|since|after|before)\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)(?:\s+\d{1,2}(?:,?\s+\d{4})?)?\b",
        r"\b(?:in|during)\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\b",
        r"\blast\s+(?:week|month|sprint|\d+\s+days?)\b",
        r"\bthis\s+(?:past\s+)?(?:week|month)\b",
        r"\b(?:today|yesterday)\b",
    ]
    result = text
    for p in patterns:
        result = re.sub(p, "", result, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", result).strip()
