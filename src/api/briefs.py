"""Proactive AI API endpoints — morning briefs, meeting prep, contradictions, blind spots."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.auth import get_current_user
from src.config import get_config

logger = logging.getLogger("anvaya.api.briefs")

router = APIRouter(prefix="/api/v1/ai", tags=["proactive-ai"])


def _ai_configured() -> bool:
    """Check if an AI provider is configured."""
    cfg = get_config()
    if cfg.ai.provider == "ollama":
        return bool(cfg.ai.api_base)
    return bool(cfg.ai.api_key or cfg.ai.api_base)


# ---------- Request / Response Models ----------


class MorningBriefResponse(BaseModel):
    id: str
    date: str
    title: str
    content: str
    data: dict = Field(default_factory=dict)
    created_at: str


class MeetingPrepResponse(BaseModel):
    id: str
    meeting_id: str
    title: str
    content: str
    data: dict = Field(default_factory=dict)
    created_at: str


class ContradictionItem(BaseModel):
    source_id: str
    target_id: str
    source_title: str | None = None
    target_title: str | None = None
    explanation: str
    similarity: float = 0.0


class ContradictionDetectRequest(BaseModel):
    object_id: str


class ContradictionDetectResponse(BaseModel):
    object_id: str
    contradictions: list[ContradictionItem]
    total: int


class ContradictionListItem(BaseModel):
    id: str
    source_id: str
    target_id: str
    source_title: str | None = None
    target_title: str | None = None
    source_type: str | None = None
    target_type: str | None = None
    explanation: str | None = None
    strength: float = 0.0
    created_at: str


class BlindSpotItem(BaseModel):
    topic: str
    type: str = "blind_spot"
    frequency: int = 0
    mentioned_in_count: int = 0
    has_project: bool = False
    has_action: bool = False
    has_thread: bool = False
    object_id: str | None = None
    object_type: str | None = None
    last_updated: str | None = None
    why_it_matters: str = ""
    recommendation: str = ""
    priority: str = "medium"


class BlindSpotsResponse(BaseModel):
    blind_spots: list[BlindSpotItem]
    total: int


# =====================================================================
# Morning Brief
# =====================================================================


@router.get("/morning-brief", response_model=MorningBriefResponse)
async def get_morning_brief(
    force: bool = Query(False, description="Force regeneration even if today's brief exists"),
    _user: str | None = Depends(get_current_user),
) -> MorningBriefResponse:
    """Get today's morning brief. Generates one if it doesn't exist yet."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="Configure an AI provider in Settings to enable this feature.",
        )

    try:
        from src.ai.morning_brief import generate_morning_brief, get_todays_brief

        if not force:
            existing = await get_todays_brief()
            if existing:
                return MorningBriefResponse(**existing)

        result = await generate_morning_brief()
        return MorningBriefResponse(**result)

    except Exception as e:
        logger.error("Morning brief error: %s", e)
        raise HTTPException(status_code=500, detail=f"Morning brief generation failed: {e}") from e


@router.get("/morning-brief/history", response_model=list[MorningBriefResponse])
async def morning_brief_history(
    limit: int = Query(30, ge=1, le=100),
    _user: str | None = Depends(get_current_user),
) -> list[MorningBriefResponse]:
    """Get past morning briefs."""
    try:
        from src.ai.morning_brief import get_brief_history

        briefs = await get_brief_history(limit=limit)
        return [MorningBriefResponse(**b) for b in briefs]

    except Exception as e:
        logger.error("Morning brief history error: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch brief history: {e}") from e


# =====================================================================
# Meeting Prep
# =====================================================================


@router.get("/meeting-prep/{meeting_id}", response_model=MeetingPrepResponse)
async def get_meeting_prep(
    meeting_id: str,
    _user: str | None = Depends(get_current_user),
) -> MeetingPrepResponse:
    """Generate pre-meeting preparation materials for a specific meeting."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="Configure an AI provider in Settings to enable this feature.",
        )

    try:
        from src.ai.meeting_prep import generate_meeting_prep

        result = await generate_meeting_prep(meeting_id)
        return MeetingPrepResponse(**result)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        logger.error("Meeting prep error: %s", e)
        raise HTTPException(status_code=500, detail=f"Meeting prep generation failed: {e}") from e


# =====================================================================
# Contradiction Detection
# =====================================================================


@router.post("/detect-contradictions", response_model=ContradictionDetectResponse)
async def detect_contradictions(
    req: ContradictionDetectRequest,
    _user: str | None = Depends(get_current_user),
) -> ContradictionDetectResponse:
    """Run contradiction detection for a specific object against the knowledge base."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="Configure an AI provider in Settings to enable this feature.",
        )

    try:
        from src.ai.contradictions import detect_contradictions as _detect

        results = await _detect(req.object_id)
        return ContradictionDetectResponse(
            object_id=req.object_id,
            contradictions=[ContradictionItem(**c) for c in results],
            total=len(results),
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        logger.error("Contradiction detection error: %s", e)
        raise HTTPException(status_code=500, detail=f"Contradiction detection failed: {e}") from e


@router.get("/contradictions", response_model=list[ContradictionListItem])
async def list_contradictions(
    limit: int = Query(50, ge=1, le=200),
    _user: str | None = Depends(get_current_user),
) -> list[ContradictionListItem]:
    """List all detected contradictions."""
    try:
        from src.ai.contradictions import list_contradictions as _list

        results = await _list(limit=limit)
        return [ContradictionListItem(**c) for c in results]

    except Exception as e:
        logger.error("List contradictions error: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to list contradictions: {e}") from e


# =====================================================================
# Blind Spot Detection
# =====================================================================


@router.get("/blind-spots", response_model=BlindSpotsResponse)
async def get_blind_spots(
    _user: str | None = Depends(get_current_user),
) -> BlindSpotsResponse:
    """Identify topics frequently mentioned but never actioned."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="Configure an AI provider in Settings to enable this feature.",
        )

    try:
        from src.ai.blind_spots import detect_blind_spots

        results = await detect_blind_spots()
        return BlindSpotsResponse(
            blind_spots=[BlindSpotItem(**bs) for bs in results],
            total=len(results),
        )

    except Exception as e:
        logger.error("Blind spots error: %s", e)
        raise HTTPException(status_code=500, detail=f"Blind spot detection failed: {e}") from e
