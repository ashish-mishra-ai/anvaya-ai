"""Insights API — communities and proactive intelligence."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from src.auth import get_current_user

logger = logging.getLogger("anvaya.api.insights")

router = APIRouter(prefix="/api/v1", tags=["insights"])


class InsightResponse(BaseModel):
    id: str
    type: str
    title: str
    description: str
    related_notes: list[dict] = []
    priority: str = "medium"
    created_at: str = ""


class CommunityResponse(BaseModel):
    id: str
    index: int
    label: str
    note_count: int
    notes: list[dict] = []
    connection_explanations: list[str] = []
    summary: str = ""
    detected_at: str = ""


@router.get("/insights", response_model=list[InsightResponse])
async def get_insights(
    limit: int = Query(10, ge=1, le=50),
    _user: str | None = Depends(get_current_user),
) -> list[InsightResponse]:
    """Get proactive insights — things the user should know about."""
    from src.ai.proactive import generate_insights

    insights = await generate_insights(limit=limit)
    return [InsightResponse(**i) for i in insights]


@router.get("/communities", response_model=list[CommunityResponse])
async def get_communities(
    min_strength: float = Query(0.25, ge=0.0, le=1.0),
    summarize: bool = Query(False, description="Generate AI summaries (slow)"),
    _user: str | None = Depends(get_current_user),
) -> list[CommunityResponse]:
    """Detect note communities (thematic clusters) from the knowledge graph."""
    from src.ai.communities import detect_communities, summarize_community

    communities = await detect_communities(min_strength=min_strength)

    results = []
    for comm in communities:
        summary = ""
        if summarize:
            summary = await summarize_community(comm)
        results.append(
            CommunityResponse(
                summary=summary,
                **comm,
            )
        )

    return results


@router.get("/memory/stats")
async def memory_stats(
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Get memory tier statistics."""
    from src.ai.memory import get_memory_stats

    return await get_memory_stats()


@router.post("/memory/decay")
async def run_memory_decay(
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Run memory decay cycle — decays activation, promotes notes."""
    from src.ai.memory import run_decay

    return await run_decay()


@router.post("/memory/initialize")
async def initialize_memory(
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Initialize memory tiers for all notes."""
    from src.ai.memory import initialize_tiers

    return await initialize_tiers()


@router.get("/memory/activated")
async def activated_notes(
    limit: int = Query(10, ge=1, le=50),
    _user: str | None = Depends(get_current_user),
) -> list[dict]:
    """Get notes ordered by activation level."""
    from src.ai.memory import get_activated_notes

    return await get_activated_notes(limit=limit)
