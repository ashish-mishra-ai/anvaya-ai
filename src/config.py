"""Anvaya configuration loader."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml  # type: ignore[import-untyped]


@dataclass
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 8080
    cors_origins: str = "*"


@dataclass
class AuthConfig:
    password: str = ""


@dataclass
class AIConfig:
    provider: str = "ollama"
    model: str = "llama3.2"
    api_base: str = "http://localhost:11434"
    api_key: str = ""


@dataclass
class EmbeddingsConfig:
    provider: str = "local"
    model: str = "all-MiniLM-L6-v2"
    dimension: int = 384


@dataclass
class DataConfig:
    db_path: str = "./data/anvaya.db"
    models_path: str = "./data/models"


@dataclass
class FeaturesConfig:
    auto_link: bool = True
    auto_tag: bool = True
    meeting_intelligence: bool = True
    weekly_digest: bool = True
    digest_day: str = "sunday"
    # When true, near-duplicate entity merges may call the configured LLM with short note snippets.
    # Set false if you use a cloud provider and want to avoid background egress during entity extraction.
    entity_resolution_llm: bool = True


@dataclass
class AppConfig:
    server: ServerConfig = field(default_factory=ServerConfig)
    auth: AuthConfig = field(default_factory=AuthConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    embeddings: EmbeddingsConfig = field(default_factory=EmbeddingsConfig)
    data: DataConfig = field(default_factory=DataConfig)
    features: FeaturesConfig = field(default_factory=FeaturesConfig)


def _merge(dataclass_obj: object, d: dict) -> None:  # type: ignore[type-arg]
    """Merge a dict into a dataclass, ignoring unknown keys."""
    for key, val in d.items():
        if hasattr(dataclass_obj, key):
            setattr(dataclass_obj, key, val)


def load_config(path: str | Path | None = None) -> AppConfig:
    """Load config from YAML file. Falls back to defaults if missing."""
    cfg = AppConfig()
    if path is None:
        path = os.environ.get("ANVAYA_CONFIG", "config.yaml")
    p = Path(path)
    if p.exists():
        with open(p) as f:
            raw = yaml.safe_load(f) or {}
        if "server" in raw:
            _merge(cfg.server, raw["server"])
        if "auth" in raw:
            _merge(cfg.auth, raw["auth"])
        if "ai" in raw:
            _merge(cfg.ai, raw["ai"])
        if "embeddings" in raw:
            _merge(cfg.embeddings, raw["embeddings"])
        if "data" in raw:
            _merge(cfg.data, raw["data"])
        if "features" in raw:
            _merge(cfg.features, raw["features"])
    # Env overrides
    if env_provider := os.environ.get("ANVAYA_AI_PROVIDER"):
        cfg.ai.provider = env_provider
    if env_model := os.environ.get("ANVAYA_AI_MODEL"):
        cfg.ai.model = env_model
    if env_key := os.environ.get("ANVAYA_AI_API_KEY"):
        cfg.ai.api_key = env_key
    if env_base := os.environ.get("ANVAYA_AI_API_BASE"):
        cfg.ai.api_base = env_base
    if env_pw := os.environ.get("ANVAYA_AUTH_PASSWORD"):
        cfg.auth.password = env_pw
    if env_cors := os.environ.get("ANVAYA_CORS_ORIGINS"):
        cfg.server.cors_origins = env_cors  # comma-separated origins
    _erl = os.environ.get("ANVAYA_ENTITY_RESOLUTION_LLM", "").strip().lower()
    if _erl in ("0", "false", "no", "off"):
        cfg.features.entity_resolution_llm = False
    return cfg


# Global config singleton
_config: AppConfig | None = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reset_config() -> None:
    global _config
    _config = None


def litellm_kwargs() -> dict:
    """Build LiteLLM completion kwargs from the current config.

    Returns a dict with ``model`` (properly prefixed for the provider),
    ``api_base`` (when needed), and ``api_key`` (when set).  AI modules
    should spread this into their ``litellm.acompletion(**kwargs)`` calls
    instead of hand-building the model string.
    """
    cfg = get_config()
    model = cfg.ai.model

    # LiteLLM needs a provider prefix for routing.
    # If the user already included a '/' it likely has the prefix (e.g.
    # "ollama/qwen3:1.7b" or "openrouter/openai/gpt-oss-20b:free").
    if "/" not in model:
        model = f"{cfg.ai.provider}/{model}"
    elif cfg.ai.provider == "openrouter" and not model.startswith("openrouter/"):
        # e.g. model="openai/gpt-oss-20b:free" → "openrouter/openai/gpt-oss-20b:free"
        model = f"openrouter/{model}"

    kw: dict = {"model": model}

    # api_base needed for ollama, openrouter, and custom providers
    if cfg.ai.provider in ("ollama", "openrouter", "custom"):
        kw["api_base"] = cfg.ai.api_base

    if cfg.ai.api_key:
        kw["api_key"] = cfg.ai.api_key

    return kw
