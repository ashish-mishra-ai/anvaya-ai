"""Meeting transcribe upload limits."""

import pytest


@pytest.mark.asyncio
async def test_transcribe_rejects_oversized_upload(client, monkeypatch):
    monkeypatch.setenv("ANVAYA_MEETING_MAX_UPLOAD_BYTES", "80")
    r = await client.post(
        "/api/v1/meeting/transcribe",
        files={"file": ("x.webm", b"y" * 500, "audio/webm")},
    )
    assert r.status_code == 413
    detail = str(r.json().get("detail", "")).lower()
    assert "limit" in detail or "exceeds" in detail or "bytes" in detail
