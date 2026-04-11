"""Optional local observability — LangSmith / Phoenix-style OTLP-friendly JSONL export."""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("anvaya.observability")


def trace_event(
    name: str,
    payload: dict[str, Any],
    *,
    provider: str | None = None,
) -> None:
    """Append one JSON line to data/observability/traces.jsonl when ANVAYA_OBSERVABILITY=1."""
    if os.environ.get("ANVAYA_OBSERVABILITY", "").lower() not in ("1", "true", "yes"):
        return
    base = Path(os.environ.get("ANVAYA_DATA_DIR", ".")) / "data" / "observability"
    try:
        base.mkdir(parents=True, exist_ok=True)
        rec = {
            "ts": datetime.now(UTC).isoformat(),
            "name": name,
            "provider": provider or os.environ.get("ANVAYA_OBSERVABILITY_PROVIDER", "local"),
            "payload": payload,
        }
        path = base / "traces.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.debug("observability export skipped: %s", e)


def emit_llm_span(model: str, input_tokens: int | None, output_text_len: int) -> None:
    trace_event(
        "llm.completion",
        {"model": model, "input_tokens": input_tokens, "output_chars": output_text_len},
    )


def emit_search_span(query: str, mode: str, result_count: int) -> None:
    trace_event("search.hybrid", {"query": query[:200], "mode": mode, "results": result_count})
