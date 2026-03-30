"""Settings API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends

from src.auth import get_current_user
from src.config import get_config
from src.database import get_db
from src.models import SettingsResponse, SettingsUpdate

logger = logging.getLogger("anvaya.api.settings")

router = APIRouter(prefix="/api/v1", tags=["settings"])


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(
    _user: str | None = Depends(get_current_user),
) -> SettingsResponse:
    """Return current settings (API key masked)."""
    cfg = get_config()
    return SettingsResponse(
        ai_provider=cfg.ai.provider,
        ai_model=cfg.ai.model,
        ai_api_base=cfg.ai.api_base,
        embeddings_provider=cfg.embeddings.provider,
        embeddings_model=cfg.embeddings.model,
        auto_link=cfg.features.auto_link,
        auto_tag=cfg.features.auto_tag,
        meeting_intelligence=cfg.features.meeting_intelligence,
        weekly_digest=cfg.features.weekly_digest,
    )


@router.put("/settings", response_model=SettingsResponse)
async def update_settings(
    update: SettingsUpdate,
    _user: str | None = Depends(get_current_user),
) -> SettingsResponse:
    """Update settings — writes to both DB and in-memory config."""
    cfg = get_config()
    db = await get_db()

    # Map settings to config attributes and DB keys
    mapping = {
        "ai_provider": ("ai", "provider"),
        "ai_model": ("ai", "model"),
        "ai_api_base": ("ai", "api_base"),
        "ai_api_key": ("ai", "api_key"),
        "embeddings_provider": ("embeddings", "provider"),
        "embeddings_model": ("embeddings", "model"),
        "auto_link": ("features", "auto_link"),
        "auto_tag": ("features", "auto_tag"),
        "meeting_intelligence": ("features", "meeting_intelligence"),
        "weekly_digest": ("features", "weekly_digest"),
    }

    for field_name, (section, attr) in mapping.items():
        value = getattr(update, field_name, None)
        if value is not None:
            # Update in-memory config
            section_obj = getattr(cfg, section)
            setattr(section_obj, attr, value)

            # Persist to DB
            db_value = str(value) if not isinstance(value, str) else value
            await db.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (f"{section}.{attr}", db_value),
            )

    await db.commit()
    logger.info("Settings updated")

    return SettingsResponse(
        ai_provider=cfg.ai.provider,
        ai_model=cfg.ai.model,
        ai_api_base=cfg.ai.api_base,
        embeddings_provider=cfg.embeddings.provider,
        embeddings_model=cfg.embeddings.model,
        auto_link=cfg.features.auto_link,
        auto_tag=cfg.features.auto_tag,
        meeting_intelligence=cfg.features.meeting_intelligence,
        weekly_digest=cfg.features.weekly_digest,
    )
