"""Embedding generation for Anvaya — ONNX local or external API."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import httpx
import numpy as np

from src.config import get_config

logger = logging.getLogger("anvaya.embeddings")

# Global ONNX session (lazy loaded)
_onnx_session = None
_tokenizer = None


def _get_model_dir() -> Path:
    cfg = get_config()
    return Path(cfg.data.models_path)


async def download_model() -> Path:
    """Download the ONNX model and tokenizer if not present."""
    model_dir = _get_model_dir()
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "model.onnx"
    tokenizer_path = model_dir / "tokenizer.json"

    base_url = "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/onnx"
    tokenizer_url = "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/tokenizer.json"

    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        if not model_path.exists():
            logger.info("Downloading ONNX model (~30MB)...")
            resp = await client.get(f"{base_url}/model.onnx")
            resp.raise_for_status()
            model_path.write_bytes(resp.content)
            logger.info("Model downloaded: %s", model_path)

        if not tokenizer_path.exists():
            logger.info("Downloading tokenizer...")
            resp = await client.get(tokenizer_url)
            resp.raise_for_status()
            tokenizer_path.write_bytes(resp.content)
            logger.info("Tokenizer downloaded: %s", tokenizer_path)

    return model_path


def _load_onnx_session():  # type: ignore[no-untyped-def]
    """Load ONNX runtime session (lazy, once)."""
    global _onnx_session, _tokenizer
    if _onnx_session is not None:
        return _onnx_session, _tokenizer

    model_dir = _get_model_dir()
    model_path = model_dir / "model.onnx"
    tokenizer_path = model_dir / "tokenizer.json"

    if not model_path.exists():
        raise FileNotFoundError(
            f"ONNX model not found at {model_path}. Run the setup first."
        )

    import onnxruntime as ort
    from tokenizers import Tokenizer

    _onnx_session = ort.InferenceSession(
        str(model_path),
        providers=["CPUExecutionProvider"],
    )
    _tokenizer = Tokenizer.from_file(str(tokenizer_path))
    _tokenizer.enable_padding(pad_id=0, pad_token="[PAD]", length=128)
    _tokenizer.enable_truncation(max_length=128)

    logger.info("ONNX embedding model loaded")
    return _onnx_session, _tokenizer


def _mean_pooling(model_output: np.ndarray, attention_mask: np.ndarray) -> np.ndarray:
    """Mean Pooling — take attention mask into account for averaging."""
    token_embeddings = model_output
    input_mask_expanded = np.expand_dims(attention_mask, -1).astype(np.float32)
    sum_embeddings = np.sum(token_embeddings * input_mask_expanded, axis=1)
    sum_mask = np.clip(np.sum(input_mask_expanded, axis=1), a_min=1e-9, a_max=None)
    return sum_embeddings / sum_mask


def _normalize(vectors: np.ndarray) -> np.ndarray:
    """L2 normalize vectors."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, a_min=1e-9, a_max=None)


def embed_local(texts: list[str]) -> list[np.ndarray]:
    """Generate embeddings using local ONNX model."""
    session, tokenizer = _load_onnx_session()

    encoded = tokenizer.encode_batch(texts)
    input_ids = np.array([e.ids for e in encoded], dtype=np.int64)
    attention_mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
    token_type_ids = np.zeros_like(input_ids, dtype=np.int64)

    outputs = session.run(
        None,
        {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "token_type_ids": token_type_ids,
        },
    )

    embeddings = _mean_pooling(outputs[0], attention_mask)
    embeddings = _normalize(embeddings)
    return [embeddings[i] for i in range(len(texts))]


async def embed_openai(texts: list[str]) -> list[np.ndarray]:
    """Generate embeddings using OpenAI API."""
    cfg = get_config()
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{cfg.ai.api_base or 'https://api.openai.com'}/v1/embeddings",
            headers={"Authorization": f"Bearer {cfg.ai.api_key}"},
            json={
                "input": texts,
                "model": cfg.embeddings.model or "text-embedding-3-small",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return [np.array(item["embedding"], dtype=np.float32) for item in data["data"]]


async def embed_ollama(texts: list[str]) -> list[np.ndarray]:
    """Generate embeddings using Ollama API."""
    cfg = get_config()
    results = []
    async with httpx.AsyncClient(timeout=60.0) as client:
        for text in texts:
            resp = await client.post(
                f"{cfg.ai.api_base}/api/embeddings",
                json={
                    "model": cfg.embeddings.model or "all-minilm",
                    "prompt": text,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            results.append(np.array(data["embedding"], dtype=np.float32))
    return results


async def generate_embeddings(texts: list[str]) -> list[np.ndarray]:
    """Generate embeddings using the configured provider."""
    cfg = get_config()
    provider = cfg.embeddings.provider

    if provider == "local":
        return embed_local(texts)
    elif provider == "openai":
        return await embed_openai(texts)
    elif provider == "ollama":
        return await embed_ollama(texts)
    else:
        raise ValueError(f"Unknown embedding provider: {provider}")


async def ensure_model_ready() -> bool:
    """Ensure embedding model is available. Download if needed."""
    cfg = get_config()
    if cfg.embeddings.provider != "local":
        return True

    model_dir = _get_model_dir()
    model_path = model_dir / "model.onnx"
    if model_path.exists():
        return True

    try:
        await download_model()
        return True
    except Exception as e:
        logger.error("Failed to download model: %s", e)
        return False
