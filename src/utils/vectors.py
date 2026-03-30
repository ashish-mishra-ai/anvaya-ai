"""Vector math utilities for Anvaya."""

from __future__ import annotations

import struct

import numpy as np


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def vector_to_blob(vector: np.ndarray) -> bytes:
    """Serialize a numpy vector to bytes for SQLite BLOB storage."""
    return vector.astype(np.float32).tobytes()


def blob_to_vector(blob: bytes, dim: int = 384) -> np.ndarray:
    """Deserialize bytes from SQLite BLOB to numpy vector."""
    return np.frombuffer(blob, dtype=np.float32)


def batch_cosine_similarity(query: np.ndarray, vectors: list[np.ndarray]) -> list[float]:
    """Compute cosine similarity between a query and a list of vectors."""
    if not vectors:
        return []
    matrix = np.stack(vectors)
    query_norm = query / (np.linalg.norm(query) + 1e-10)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-10
    matrix_norm = matrix / norms
    similarities = matrix_norm @ query_norm
    return similarities.tolist()


def reciprocal_rank_fusion(
    *rankings: list[tuple[str, float]],
    k: int = 60,
) -> list[tuple[str, float]]:
    """Merge multiple ranked lists using Reciprocal Rank Fusion (RRF).

    Each ranking is a list of (id, score) tuples.
    Returns merged list of (id, fused_score) sorted by score desc.
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, (item_id, _score) in enumerate(ranking):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
