"""Meeting capture — local STT upload endpoint (optional faster-whisper)."""

from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import logging
import os
import tempfile
import threading
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from src.auth import get_current_user
from src.database import get_db

logger = logging.getLogger("anvaya.api.meeting")

_DEFAULT_MAX_UPLOAD = 25 * 1024 * 1024
_READ_CHUNK = 1024 * 1024


async def _read_upload_limited(upload: UploadFile, max_bytes: int) -> bytes:
    """Read upload in chunks; reject bodies larger than max_bytes (DoS mitigation)."""
    buf = bytearray()
    while True:
        chunk = await upload.read(_READ_CHUNK)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Upload exceeds limit of {max_bytes} bytes (set ANVAYA_MEETING_MAX_UPLOAD_BYTES).",
            )
    return bytes(buf)


router = APIRouter(prefix="/api/v1", tags=["meeting"])

_whisper_lock = threading.Lock()
_whisper_model = None
_whisper_key: tuple[str, str, str] | None = None


def _get_whisper_model() -> Any:
    """Single cached Whisper model (expensive to load; ~GB-scale weights)."""
    global _whisper_model, _whisper_key
    from faster_whisper import WhisperModel

    name = os.environ.get("ANVAYA_WHISPER_MODEL", "distil-large-v3")
    device = os.environ.get("ANVAYA_WHISPER_DEVICE", "cpu")
    compute_type = os.environ.get("ANVAYA_WHISPER_COMPUTE", "int8")
    key = (name, device, compute_type)
    with _whisper_lock:
        if _whisper_model is None or _whisper_key != key:
            _whisper_model = WhisperModel(name, device=device, compute_type=compute_type)
            _whisper_key = key
        return _whisper_model


def _transcribe_path(path: str) -> tuple[str, Any]:
    model = _get_whisper_model()
    segments, info = model.transcribe(path, beam_size=5)
    text = "".join(s.text for s in segments).strip()
    return text, info


@router.post("/meeting/transcribe")
async def transcribe_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = None,
    _user: str | None = Depends(get_current_user),
) -> dict:
    """Transcribe audio (webm/ogg/wav) using faster-whisper when installed; create a meeting note."""
    max_bytes = int(os.environ.get("ANVAYA_MEETING_MAX_UPLOAD_BYTES", str(_DEFAULT_MAX_UPLOAD)))
    if max_bytes < 1:
        max_bytes = _DEFAULT_MAX_UPLOAD

    raw = await _read_upload_limited(file, max_bytes)
    if not raw:
        raise HTTPException(status_code=400, detail="Empty upload")

    if importlib.util.find_spec("faster_whisper") is None:
        raise HTTPException(
            status_code=503,
            detail="Install meeting extras: pip install 'anvaya[meeting]' (faster-whisper).",
        )

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(raw)
        path = tmp.name

    try:
        text, info = await asyncio.to_thread(_transcribe_path, path)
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
