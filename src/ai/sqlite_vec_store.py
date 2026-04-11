"""sqlite-vec integration — ANN search over note embeddings (optional acceleration layer)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import numpy as np

from src.config import get_config

if TYPE_CHECKING:
    import aiosqlite

logger = logging.getLogger("anvaya.sqlite_vec")

# Per-connection: aiosqlite opens new SQLite handles; vec0 must load on each.
_connections_with_vec: set[int] = set()
_connections_vec_failed: set[int] = set()


async def try_load_sqlite_vec(db: aiosqlite.Connection) -> bool:
    """Load sqlite-vec extension into this connection."""
    cid = id(db)
    if cid in _connections_with_vec:
        return True
    if cid in _connections_vec_failed:
        return False
    try:
        import sqlite_vec

        await db.enable_load_extension(True)
        await db.load_extension(sqlite_vec.loadable_path())
        await db.enable_load_extension(False)
        _connections_with_vec.add(cid)
        logger.info("sqlite-vec extension loaded")
        return True
    except Exception as e:
        logger.warning("sqlite-vec unavailable (falling back to numpy ANN): %s", e)
        _connections_vec_failed.add(cid)
        return False


def embedding_dimension() -> int:
    return get_config().embeddings.dimension


async def ensure_vec_schema(db: aiosqlite.Connection) -> bool:
    """Create vec0 virtual table + mapping table when extension is available."""
    if not await try_load_sqlite_vec(db):
        return False

    dim = embedding_dimension()
    await db.execute(
        """CREATE TABLE IF NOT EXISTS note_vec_map (
            note_id TEXT PRIMARY KEY,
            vec_rowid INTEGER NOT NULL UNIQUE,
            FOREIGN KEY (note_id) REFERENCES notes(id)
        )"""
    )
    row = await db.execute_fetchall(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='note_vec_index'",
    )
    if not row:
        await db.execute(f"CREATE VIRTUAL TABLE note_vec_index USING vec0(embedding float[{dim}])")
        logger.info("Created note_vec_index (vec0) with dim=%s", dim)
    await db.commit()
    return True


async def sync_note_to_vec_index(note_id: str, vector: np.ndarray) -> None:
    """Upsert a note's embedding into the vec0 index (call after embeddings table write)."""
    from src.database import get_db

    db = await get_db()
    if not await ensure_vec_schema(db):
        return

    vec = vector.astype(np.float32)
    if vec.shape[0] != embedding_dimension():
        logger.debug("Skip vec sync — dimension mismatch")
        return

    rows = await db.execute_fetchall("SELECT vec_rowid FROM note_vec_map WHERE note_id = ?", (note_id,))
    if rows:
        old_rid = rows[0]["vec_rowid"]
        await db.execute("DELETE FROM note_vec_index WHERE rowid = ?", (old_rid,))

    max_row = await db.execute_fetchall("SELECT COALESCE(MAX(rowid), 0) AS m FROM note_vec_index")
    next_rid = int(max_row[0]["m"]) + 1

    await db.execute(
        "INSERT INTO note_vec_index (rowid, embedding) VALUES (?, ?)",
        (next_rid, vec),
    )
    await db.execute(
        """INSERT INTO note_vec_map (note_id, vec_rowid) VALUES (?, ?)
           ON CONFLICT(note_id) DO UPDATE SET vec_rowid = excluded.vec_rowid""",
        (note_id, next_rid),
    )
    await db.commit()


async def knn_search_note_ids(query_vec: np.ndarray, k: int = 50) -> list[tuple[str, float]]:
    """Return (note_id, distance) using sqlite-vec KNN; lower distance is better."""
    from src.database import get_db

    db = await get_db()
    if not await ensure_vec_schema(db):
        return []

    q = query_vec.astype(np.float32)
    if q.shape[0] != embedding_dimension():
        return []

    rows = await db.execute_fetchall(
        """WITH knn AS (
               SELECT rowid, distance FROM note_vec_index WHERE embedding MATCH ? AND k = ?
           )
           SELECT m.note_id AS note_id, knn.distance AS distance
           FROM knn
           JOIN note_vec_map AS m ON m.vec_rowid = knn.rowid
           JOIN notes n ON n.id = m.note_id AND n.deleted_at IS NULL
           ORDER BY knn.distance""",
        (q, k),
    )
    return [(str(r["note_id"]), float(r["distance"])) for r in rows]
