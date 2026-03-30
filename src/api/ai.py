"""AI API endpoints — chat, connections, synthesis."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from src.auth import get_current_user
from src.config import get_config
from src.database import get_db
from src.models import (
    ChatRequest,
    ChatResponse,
    ChatSource,
    ConnectionResponse,
    NoteResponse,
    SynthesizeRequest,
    SynthesizeResponse,
    TagResponse,
)

logger = logging.getLogger("anvaya.api.ai")

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


def _ai_configured() -> bool:
    """Check if an AI provider is configured."""
    cfg = get_config()
    if cfg.ai.provider == "ollama":
        return bool(cfg.ai.api_base)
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
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            conversation_id=conversation_id,
        )
    except Exception as e:
        logger.error("Chat error: %s", e)
        raise HTTPException(status_code=500, detail=f"AI chat failed: {e}")


@router.get("/connections/{note_id}", response_model=list[ConnectionResponse])
async def get_connections(
    note_id: str,
    _user: str | None = Depends(get_current_user),
) -> list[ConnectionResponse]:
    """Get connections (related notes) for a given note."""
    db = await get_db()
    # Check note exists
    note_rows = await db.execute_fetchall(
        "SELECT id FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,)
    )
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
            id=r["n_id"], type=r["n_type"], title=r["n_title"],
            content=r["n_content"][:200], folder_id=r["n_folder_id"],
            is_favorite=bool(r["n_is_favorite"]),
            created_at=r["n_created_at"], updated_at=r["n_updated_at"],
            deleted_at=r["n_deleted_at"], tags=[],
        )
        results.append(ConnectionResponse(
            id=r["id"], source_note_id=r["source_note_id"],
            target_note_id=r["target_note_id"], type=r["type"],
            strength=r["strength"], explanation=r["explanation"],
            created_at=r["created_at"], target_note=target_note,
        ))

    for r in reverse_rows:
        target_note = NoteResponse(
            id=r["n_id"], type=r["n_type"], title=r["n_title"],
            content=r["n_content"][:200], folder_id=r["n_folder_id"],
            is_favorite=bool(r["n_is_favorite"]),
            created_at=r["n_created_at"], updated_at=r["n_updated_at"],
            deleted_at=r["n_deleted_at"], tags=[],
        )
        results.append(ConnectionResponse(
            id=r["id"], source_note_id=r["source_note_id"],
            target_note_id=r["target_note_id"], type=r["type"],
            strength=r["strength"], explanation=r["explanation"],
            created_at=r["created_at"], target_note=target_note,
        ))

    return results


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize(
    req: SynthesizeRequest,
    _user: str | None = Depends(get_current_user),
) -> SynthesizeResponse:
    """Generate a digest or summary."""
    if not _ai_configured():
        raise HTTPException(
            status_code=503,
            detail="No AI provider configured. Set ai.provider and ai.api_key in settings.",
        )
    try:
        from src.ai.synthesis import weekly_digest

        now = datetime.now(timezone.utc)
        date_from = req.date_from or (now - timedelta(days=7)).strftime("%Y-%m-%d")
        date_to = req.date_to or now.strftime("%Y-%m-%d")

        result = await weekly_digest(date_from, date_to)
        return SynthesizeResponse(**result)
    except Exception as e:
        logger.error("Synthesis error: %s", e)
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {e}")
