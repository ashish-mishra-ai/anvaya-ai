"""AI API endpoints — chat, connections, synthesis, learning paths."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException

from src.auth import get_current_user
from src.config import get_config
from src.database import get_db
from src.models import (
    ChatRequest,
    ChatResponse,
    CompoundedInsight,
    ConnectionResponse,
    InstantSynthesizeRequest,
    InstantSynthesizeResponse,
    LearningPathRequest,
    LearningPathResponse,
    NoteResponse,
    SynthesizeRequest,
    SynthesizeResponse,
)

logger = logging.getLogger("anvaya.api.ai")

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


def _ai_configured() -> bool:
    """Check if an AI provider is configured."""
    cfg = get_config()
    if cfg.ai.provider == "ollama":
        return bool(cfg.ai.api_base)
    if cfg.ai.provider == "bedrock":
        return True  # Uses IAM role credentials
    return bool(cfg.ai.api_key or cfg.ai.api_base)


@router.post("/chat", response_model=ChatResponse)
async def ai_chat(
    req: ChatRequest,
    _user: str | None = Depends(get_current_user),
) -> ChatResponse:
    """RAG chat — search notes for context, then query LLM."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in settings.",
        )
    try:
        from src.ai.chat import chat

        result = await chat(req.message, req.context_note_id)
        conversation_id = req.conversation_id or str(uuid.uuid4())
        compounded = None
        if result.get("compounded"):
            compounded = CompoundedInsight(**result["compounded"])
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            conversation_id=conversation_id,
            graph_hops=result.get("graph_hops", 0),
            compounded=compounded,
            retrieval_confidence=result.get("retrieval_confidence"),
            low_confidence=bool(result.get("low_confidence")),
            crag_expanded=bool(result.get("crag_expanded")),
        )
    except Exception as e:
        logger.error("Chat error: %s", e)
        raise HTTPException(status_code=500, detail=f"AI chat failed: {e}") from e


@router.get("/connections/{note_id}", response_model=list[ConnectionResponse])
async def get_connections(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> list[ConnectionResponse]:
    """Get connections (related notes) for a given note."""
    db = await get_db()
    # Check note exists
    note_rows = await db.execute_fetchall("SELECT id FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,))
    if not note_rows:
        raise HTTPException(status_code=404, detail="Note not found")

    rows = await db.execute_fetchall(
        """SELECT c.*, n.id as n_id, n.type as n_type, n.title as n_title,
                  n.content as n_content, n.folder_id as n_folder_id,
                  n.is_favorite as n_is_favorite, n.created_at as n_created_at,
                  n.updated_at as n_updated_at, n.deleted_at as n_deleted_at
           FROM connections c
           JOIN notes n ON c.target_note_id = n.id
           WHERE c.source_note_id = ? AND n.deleted_at IS NULL
           ORDER BY c.strength DESC""",
        (note_id,),
    )

    # Also get reverse connections
    reverse_rows = await db.execute_fetchall(
        """SELECT c.*, n.id as n_id, n.type as n_type, n.title as n_title,
                  n.content as n_content, n.folder_id as n_folder_id,
                  n.is_favorite as n_is_favorite, n.created_at as n_created_at,
                  n.updated_at as n_updated_at, n.deleted_at as n_deleted_at
           FROM connections c
           JOIN notes n ON c.source_note_id = n.id
           WHERE c.target_note_id = ? AND n.deleted_at IS NULL
           ORDER BY c.strength DESC""",
        (note_id,),
    )

    results = []
    for r in rows:
        target_note = NoteResponse(
            id=r["n_id"],
            type=r["n_type"],
            title=r["n_title"],
            content=r["n_content"][:200],
            folder_id=r["n_folder_id"],
            is_favorite=bool(r["n_is_favorite"]),
            created_at=r["n_created_at"],
            updated_at=r["n_updated_at"],
            deleted_at=r["n_deleted_at"],
            tags=[],
        )
        results.append(
            ConnectionResponse(
                id=r["id"],
                source_note_id=r["source_note_id"],
                target_note_id=r["target_note_id"],
                type=r["type"],
                strength=r["strength"],
                explanation=r["explanation"],
                created_at=r["created_at"],
                target_note=target_note,
            )
        )

    for r in reverse_rows:
        target_note = NoteResponse(
            id=r["n_id"],
            type=r["n_type"],
            title=r["n_title"],
            content=r["n_content"][:200],
            folder_id=r["n_folder_id"],
            is_favorite=bool(r["n_is_favorite"]),
            created_at=r["n_created_at"],
            updated_at=r["n_updated_at"],
            deleted_at=r["n_deleted_at"],
            tags=[],
        )
        results.append(
            ConnectionResponse(
                id=r["id"],
                source_note_id=r["source_note_id"],
                target_note_id=r["target_note_id"],
                type=r["type"],
                strength=r["strength"],
                explanation=r["explanation"],
                created_at=r["created_at"],
                target_note=target_note,
            )
        )

    return results


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize(
    req: SynthesizeRequest,
    _user: str | None = Depends(get_current_user),
) -> SynthesizeResponse:
    """Generate a digest, summary, or instant synthesis.

    If object_ids is provided, performs instant synthesis across those objects.
    Otherwise falls back to weekly digest behavior.
    """
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in settings.",
        )

    # Instant synthesis path — when object_ids are provided
    if req.object_ids:
        try:
            from src.ai.synthesis import instant_synthesis

            output_format = req.output_format or "summary"
            result = await instant_synthesis(req.object_ids, output_format)
            return SynthesizeResponse(
                title=result["title"],
                content=result["content"],
                format=result["format"],
                source_count=result["source_count"],
                source_ids=result["source_ids"],
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        except Exception as e:
            logger.error("Instant synthesis error: %s", e)
            raise HTTPException(status_code=500, detail=f"Instant synthesis failed: {e}") from e

    # Weekly digest path
    try:
        from src.ai.synthesis import weekly_digest

        now = datetime.now(UTC)
        date_from = req.date_from or (now - timedelta(days=7)).strftime("%Y-%m-%d")
        date_to = req.date_to or now.strftime("%Y-%m-%d")

        result = await weekly_digest(date_from, date_to)
        return SynthesizeResponse(**result)
    except Exception as e:
        logger.error("Synthesis error: %s", e)
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {e}") from e


@router.post("/instant-synthesize", response_model=InstantSynthesizeResponse)
async def instant_synthesize(
    req: InstantSynthesizeRequest,
    _user: str | None = Depends(get_current_user),
) -> InstantSynthesizeResponse:
    """Instant synthesis — select objects and generate a structured output.

    Dedicated endpoint for instant synthesis (alternative to POST /synthesize with object_ids).
    """
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in Settings.",
        )
    try:
        from src.ai.synthesis import instant_synthesis

        result = await instant_synthesis(req.object_ids, req.output_format)
        return InstantSynthesizeResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error("Instant synthesis error: %s", e)
        raise HTTPException(status_code=500, detail=f"Instant synthesis failed: {e}") from e


@router.post("/learning-path", response_model=LearningPathResponse)
async def learning_path(
    req: LearningPathRequest,
    _user: str | None = Depends(get_current_user),
) -> LearningPathResponse:
    """Generate a learning path based on the user's notes.

    Analyzes notes related to the given topic/tag and identifies:
    - What the user has mastered
    - Intermediate knowledge areas
    - Knowledge gaps
    - Missing concepts
    - Recommended learning path
    """
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in Settings.",
        )
    if not req.topic and not req.tag:
        raise HTTPException(
            status_code=400,
            detail="At least one of 'topic' or 'tag' must be provided.",
        )
    try:
        from src.ai.learning import generate_learning_path

        result = await generate_learning_path(topic=req.topic, tag=req.tag)
        return LearningPathResponse(**result)
    except Exception as e:
        logger.error("Learning path error: %s", e)
        raise HTTPException(status_code=500, detail=f"Learning path generation failed: {e}") from e
