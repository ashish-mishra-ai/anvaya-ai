"""Entity resolution LLM gating."""

import pytest


@pytest.mark.asyncio
async def test_llm_same_entity_skips_when_feature_off(monkeypatch):
    from src.ai.entity_resolution import _llm_same_entity
    from src.config import get_config, reset_config

    reset_config()
    try:
        cfg = get_config()
        monkeypatch.setattr(cfg.features, "entity_resolution_llm", False)
        assert await _llm_same_entity("Alice", "Alicia", "person", "ctx1", "ctx2") is False
    finally:
        reset_config()
