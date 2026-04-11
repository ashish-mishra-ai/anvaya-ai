"""Meeting capture — local STT upload endpoint (optional faster-whisper)."""

from __future__ import annotations

import contextlib
import logging
import os
import tempfile
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from src.auth import get_current_user
from src.database import get_db

logger = logging.getLogger("anvaya.api.meeting")

router = APIRouter(prefix="/api/v1", tags=["meeting"])


@router.post("/meeting/transcribe")
async def transcribe_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = None,
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Transcribe audio (webm/ogg/wav) using faster-whisper when installed; create a meeting note."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail="Install meeting extras: pip install 'anvaya[meeting]' (faster-whisper).",
        ) from e

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty upload")

    model_name = os.environ.get("ANVAYA_WHISPER_MODEL", "distil-large-v3")
    device = os.environ.get("ANVAYA_WHISPER_DEVICE", "cpu")
    compute_type = os.environ.get("ANVAYA_WHISPER_COMPUTE", "int8")

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(raw)
        path = tmp.name

    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
        segments, info = model.transcribe(path, beam_size=5)
        text = "".join(s.text for s in segments).strip()
    finally:
        with contextlib.suppress(OSError):
            os.unlink(path)

    if not text:
        raise HTTPException(status_code=422, detail="No speech detected")

    note_id = str(uuid.uuid4())
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    t = title or f"Meeting transcript {now[:16]}"
    db = await get_db()
    await db.execute(
        """INSERT INTO notes (id, type, title, content, created_at, updated_at)
           VALUES (?, 'meeting', ?, ?, ?, ?)""",
        (note_id, t, text, now, now),
    )
    await db.commit()

    try:
        from src.ai.tasks import process_note

        background_tasks.add_task(process_note, note_id)
    except Exception as e:
        logger.warning("Background processing: %s", e)

    return {
        "note_id": note_id,
        "title": t,
        "language": getattr(info, "language", None),
        "text_preview": text[:500],
    }
