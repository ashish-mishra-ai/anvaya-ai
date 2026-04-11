"""Style API endpoints — manage writing samples and generate styled text."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.auth import get_current_user
from src.config import get_config

logger = logging.getLogger("anvaya.api.style")

router = APIRouter(prefix="/style", tags=["style"])


# --- Request/Response models ---


class StyleSampleCreate(BaseModel):
    context: str = Field(
        default="general",
        description="Writing context: 'email', 'meeting_summary', 'status_update', 'decision', 'general'",
    )
    sample_text: str = Field(
        ...,
        min_length=10,
        description="Example of the user's writing",
    )


class StyleSampleResponse(BaseModel):
    id: str
    context: str | None = None
    sample_text: str
    created_at: str


class StyleGenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="What to write about")
    context: str = Field(default="general", description="Style context to match")
    max_tokens: int = Field(default=500, ge=50, le=4000)


class StyleGenerateResponse(BaseModel):
    generated_text: str
    context: str
    samples_used: int


# --- Helpers ---


def _ai_configured() -> bool:
    cfg = get_config()
    if cfg.ai.provider == "ollama":
        return bool(cfg.ai.api_base)
    return bool(cfg.ai.api_key or cfg.ai.api_base)


# --- Endpoints ---


@router.post("/sample", response_model=StyleSampleResponse)
async def add_sample(
    req: StyleSampleCreate,
    _user: str | None = Depends(get_current_user),
) -> StyleSampleResponse:
    """Manually add a writing sample for style learning."""
    try:
        from src.ai.style import add_style_sample, get_style_samples

        sample_id = await add_style_sample(req.context, req.sample_text)

        # Fetch the created sample to return full details
        samples = await get_style_samples(limit=1)
        for s in samples:
            if s["id"] == sample_id:
                return StyleSampleResponse(**s)

        # Fallback
        return StyleSampleResponse(
            id=sample_id,
            context=req.context,
            sample_text=req.sample_text,
            created_at="",
        )
    except Exception as e:
        logger.error("Failed to add style sample: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to add style sample: {e}") from e


@router.post("/generate", response_model=StyleGenerateResponse)
async def generate_styled_text(
    req: StyleGenerateRequest,
    _user: str | None = Depends(get_current_user),
) -> StyleGenerateResponse:
    """Generate text in the user's writing style."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in Settings.",
        )
    try:
        from src.ai.style import generate_in_style, get_style_samples

        text = await generate_in_style(req.prompt, req.context, req.max_tokens)

        # Count how many samples were available
        samples = await get_style_samples(context=req.context)
        return StyleGenerateResponse(
            generated_text=text,
            context=req.context,
            samples_used=len(samples),
        )
    except RuntimeError as e:
        logger.error("Style generation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        logger.error("Style generation error: %s", e)
        raise HTTPException(status_code=500, detail=f"Style generation failed: {e}") from e


@router.get("/samples", response_model=list[StyleSampleResponse])
async def list_samples(
    context: str | None = None,
    _user: str | None = Depends(get_current_user),
) -> list[StyleSampleResponse]:
    """List stored writing samples, optionally filtered by context."""
    try:
        from src.ai.style import get_style_samples

        samples = await get_style_samples(context=context)
        return [StyleSampleResponse(**s) for s in samples]
    except Exception as e:
        logger.error("Failed to list style samples: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to list samples: {e}") from e


@router.delete("/samples/{sample_id}")
async def delete_sample(
    sample_id: str,
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Delete a writing sample by ID."""
    try:
        from src.ai.style import delete_style_sample

        deleted = await delete_style_sample(sample_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Sample not found")
        return {"deleted": True, "id": sample_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete style sample: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to delete sample: {e}") from e
