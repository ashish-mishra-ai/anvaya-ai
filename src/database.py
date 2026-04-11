"""Database setup, migrations, and helpers for Anvaya."""

from __future__ import annotations

import logging
from pathlib import Path

import aiosqlite

from src.config import get_config

logger = logging.getLogger("anvaya.database")

_db: aiosqlite.Connection | None = None

SCHEMA_SQL = """
-- Notes (kept for backward compatibility)
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    type TEXT DEFAULT 'note',
    title TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    folder_id TEXT,
    is_favorite INTEGER DEFAULT 0,
    memory_tier TEXT DEFAULT 'sensory',  -- sensory, episodic, semantic, procedural
    activation REAL DEFAULT 0.5,  -- 0.0 to 1.0, current activation level
    access_count INTEGER DEFAULT 0,
    last_accessed TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    deleted_at TEXT,
    FOREIGN KEY (folder_id) REFERENCES folders(id)
);

-- Objects (generalized typed objects — superset of notes)
CREATE TABLE IF NOT EXISTS objects (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL DEFAULT 'note',
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    metadata JSON DEFAULT '{}',
    space_id TEXT,
    is_favorite INTEGER DEFAULT 0,
    freshness REAL DEFAULT 1.0,
    freshness_updated TEXT DEFAULT (datetime('now')),
    triage_status TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    deleted_at TEXT
);

-- Thread Entries (for Thinking Threads)
CREATE TABLE IF NOT EXISTS thread_entries (
    id TEXT PRIMARY KEY,
    thread_id TEXT NOT NULL,
    content TEXT NOT NULL,
    entry_type TEXT DEFAULT 'update',
    linked_object_id TEXT,
    version_label TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Meeting Transcripts
CREATE TABLE IF NOT EXISTS transcripts (
    id TEXT PRIMARY KEY,
    meeting_id TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    segments TEXT DEFAULT '[]',
    model TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Communication Style Samples
CREATE TABLE IF NOT EXISTS style_samples (
    id TEXT PRIMARY KEY,
    context TEXT,
    sample_text TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Plugin Registry
CREATE TABLE IF NOT EXISTS plugins (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT,
    enabled INTEGER DEFAULT 1,
    config TEXT DEFAULT '{}',
    installed_at TEXT DEFAULT (datetime('now'))
);

-- Object Tags (link objects to tags)
CREATE TABLE IF NOT EXISTS object_tags (
    object_id TEXT,
    tag_id TEXT,
    confidence REAL DEFAULT 1.0,
    source TEXT DEFAULT 'manual',
    PRIMARY KEY (object_id, tag_id)
);

-- Folders
CREATE TABLE IF NOT EXISTS folders (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id TEXT,
    icon TEXT,
    color TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Tags
CREATE TABLE IF NOT EXISTS tags (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    color TEXT,
    is_auto INTEGER DEFAULT 0,
    decay_rate REAL DEFAULT 0.02
);

CREATE TABLE IF NOT EXISTS note_tags (
    note_id TEXT,
    tag_id TEXT,
    confidence REAL DEFAULT 1.0,
    source TEXT DEFAULT 'manual',
    PRIMARY KEY (note_id, tag_id)
);

-- Embeddings
CREATE TABLE IF NOT EXISTS embeddings (
    id TEXT PRIMARY KEY,
    note_id TEXT NOT NULL,
    chunk_index INTEGER DEFAULT 0,
    vector BLOB NOT NULL,
    model TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (note_id) REFERENCES notes(id)
);

-- Connections
CREATE TABLE IF NOT EXISTS connections (
    id TEXT PRIMARY KEY,
    source_note_id TEXT NOT NULL,
    target_note_id TEXT NOT NULL,
    type TEXT DEFAULT 'semantic',
    strength REAL NOT NULL,
    explanation TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (source_note_id) REFERENCES notes(id),
    FOREIGN KEY (target_note_id) REFERENCES notes(id)
);

-- Entity Knowledge Graph
CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    type TEXT NOT NULL,  -- person, project, technology, decision, team, metric, concept
    first_seen TEXT DEFAULT (datetime('now')),
    last_seen TEXT DEFAULT (datetime('now')),
    mention_count INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
CREATE INDEX IF NOT EXISTS idx_entities_normalized ON entities(normalized_name);

CREATE TABLE IF NOT EXISTS entity_mentions (
    entity_id TEXT NOT NULL,
    note_id TEXT NOT NULL,
    context TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (entity_id, note_id),
    FOREIGN KEY (entity_id) REFERENCES entities(id),
    FOREIGN KEY (note_id) REFERENCES notes(id)
);

-- Action Items
CREATE TABLE IF NOT EXISTS action_items (
    id TEXT PRIMARY KEY,
    note_id TEXT NOT NULL,
    text TEXT NOT NULL,
    assignee TEXT,
    due_date TEXT,
    status TEXT DEFAULT 'todo',
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (note_id) REFERENCES notes(id)
);

-- People
CREATE TABLE IF NOT EXISTS people (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT,
    org TEXT,
    email TEXT,
    metadata JSON DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS note_people (
    note_id TEXT,
    person_id TEXT,
    PRIMARY KEY (note_id, person_id)
);

-- Object-People linking
CREATE TABLE IF NOT EXISTS object_people (
    object_id TEXT,
    person_id TEXT,
    PRIMARY KEY (object_id, person_id)
);

-- Digests
CREATE TABLE IF NOT EXISTS digests (
    id TEXT PRIMARY KEY,
    type TEXT DEFAULT 'weekly',
    title TEXT,
    content TEXT,
    metadata JSON DEFAULT '{}',
    period_start TEXT,
    period_end TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Settings
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

-- AI Jobs
CREATE TABLE IF NOT EXISTS ai_jobs (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    note_id TEXT,
    result TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

-- Indexes — notes
CREATE INDEX IF NOT EXISTS idx_notes_type ON notes(type);
CREATE INDEX IF NOT EXISTS idx_notes_folder ON notes(folder_id);
CREATE INDEX IF NOT EXISTS idx_notes_created ON notes(created_at);
CREATE INDEX IF NOT EXISTS idx_notes_deleted ON notes(deleted_at);
CREATE INDEX IF NOT EXISTS idx_embeddings_note ON embeddings(note_id);
CREATE INDEX IF NOT EXISTS idx_connections_source ON connections(source_note_id);
CREATE INDEX IF NOT EXISTS idx_connections_target ON connections(target_note_id);
CREATE INDEX IF NOT EXISTS idx_action_items_note ON action_items(note_id);
CREATE INDEX IF NOT EXISTS idx_action_items_status ON action_items(status);

-- Indexes — objects
CREATE INDEX IF NOT EXISTS idx_objects_type ON objects(type);
CREATE INDEX IF NOT EXISTS idx_objects_space ON objects(space_id);
CREATE INDEX IF NOT EXISTS idx_objects_created ON objects(created_at);
CREATE INDEX IF NOT EXISTS idx_objects_deleted ON objects(deleted_at);
CREATE INDEX IF NOT EXISTS idx_objects_triage ON objects(triage_status);
CREATE INDEX IF NOT EXISTS idx_objects_freshness ON objects(freshness);
CREATE INDEX IF NOT EXISTS idx_objects_favorite ON objects(is_favorite);
CREATE INDEX IF NOT EXISTS idx_thread_entries_thread ON thread_entries(thread_id);
CREATE INDEX IF NOT EXISTS idx_transcripts_meeting ON transcripts(meeting_id);
"""

FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title, content, content=notes, content_rowid=rowid
);

-- Triggers to keep FTS in sync
CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
END;

CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content) VALUES('delete', old.rowid, old.title, old.content);
END;

CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content) VALUES('delete', old.rowid, old.title, old.content);
    INSERT INTO notes_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
END;
"""

OBJECTS_FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS objects_fts USING fts5(
    title, content, content=objects, content_rowid=rowid
);

-- Triggers to keep objects FTS in sync
CREATE TRIGGER IF NOT EXISTS objects_ai AFTER INSERT ON objects BEGIN
    INSERT INTO objects_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
END;

CREATE TRIGGER IF NOT EXISTS objects_ad AFTER DELETE ON objects BEGIN
    INSERT INTO objects_fts(objects_fts, rowid, title, content) VALUES('delete', old.rowid, old.title, old.content);
END;

CREATE TRIGGER IF NOT EXISTS objects_au AFTER UPDATE ON objects BEGIN
    INSERT INTO objects_fts(objects_fts, rowid, title, content) VALUES('delete', old.rowid, old.title, old.content);
    INSERT INTO objects_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
END;
"""


async def _migrate_notes_to_objects(db: aiosqlite.Connection) -> None:
    """Migrate existing notes into the objects table (one-time migration)."""
    count_row = await db.execute_fetchall("SELECT COUNT(*) as cnt FROM notes")
    total = count_row[0]["cnt"]
    if total == 0:
        logger.info("No notes to migrate to objects table")
        return

    # Check if objects already has data (avoid double-migration)
    obj_count = await db.execute_fetchall("SELECT COUNT(*) as cnt FROM objects")
    if obj_count[0]["cnt"] > 0:
        logger.info("Objects table already has data — skipping migration")
        return

    logger.info("Migrating %d notes to objects table...", total)
    await db.execute(
        """INSERT INTO objects (id, type, title, content, metadata, space_id, is_favorite,
               freshness, freshness_updated, triage_status, created_at, updated_at, deleted_at)
           SELECT id, type, title, content, '{}', folder_id, is_favorite,
               1.0, datetime('now'), NULL, created_at, updated_at, deleted_at
           FROM notes"""
    )

    # Also copy note_tags into object_tags
    await db.execute(
        """INSERT OR IGNORE INTO object_tags (object_id, tag_id, confidence, source)
           SELECT note_id, tag_id, confidence, source FROM note_tags"""
    )

    await db.commit()
    logger.info("Migration complete: %d notes copied to objects table", total)


async def get_db() -> aiosqlite.Connection:
    """Get or create database connection."""
    global _db
    if _db is None:
        cfg = get_config()
        db_path = Path(cfg.data.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _db = await aiosqlite.connect(str(db_path))
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
        await _db.execute("PRAGMA busy_timeout=5000")
        await init_db(_db)
    return _db


async def init_db(db: aiosqlite.Connection) -> None:
    """Initialize database schema."""
    await db.executescript(SCHEMA_SQL)

    # Notes FTS — check if table exists first
    row = await db.execute_fetchall("SELECT name FROM sqlite_master WHERE type='table' AND name='notes_fts'")
    if not row:
        await db.executescript(FTS_SQL)

    # Objects FTS
    row = await db.execute_fetchall("SELECT name FROM sqlite_master WHERE type='table' AND name='objects_fts'")
    if not row:
        await db.executescript(OBJECTS_FTS_SQL)

    await db.commit()

    # Migrate existing notes into objects table
    await _migrate_notes_to_objects(db)

    # Add new columns to existing tables if they don't exist
    await _migrate_add_columns(db)

    try:
        from src.ai.sqlite_vec_store import ensure_vec_schema

        await ensure_vec_schema(db)
    except Exception as e:
        logger.debug("sqlite-vec schema skipped: %s", e)

    logger.info("Database initialized")


async def _migrate_add_columns(db: aiosqlite.Connection) -> None:
    """Add new columns to existing tables (safe — ignores if already present)."""
    migrations = [
        ("tags", "decay_rate", "ALTER TABLE tags ADD COLUMN decay_rate REAL DEFAULT 0.02"),
        ("people", "metadata", "ALTER TABLE people ADD COLUMN metadata JSON DEFAULT '{}'"),
        ("digests", "metadata", "ALTER TABLE digests ADD COLUMN metadata JSON DEFAULT '{}'"),
        ("notes", "memory_tier", "ALTER TABLE notes ADD COLUMN memory_tier TEXT DEFAULT 'sensory'"),
        ("notes", "activation", "ALTER TABLE notes ADD COLUMN activation REAL DEFAULT 0.5"),
        ("notes", "access_count", "ALTER TABLE notes ADD COLUMN access_count INTEGER DEFAULT 0"),
        ("notes", "last_accessed", "ALTER TABLE notes ADD COLUMN last_accessed TEXT"),
    ]
    for table, column, sql in migrations:
        try:
            # Check if column exists
            row = await db.execute_fetchall(f"PRAGMA table_info({table})")
            col_names = [r["name"] for r in row]
            if column not in col_names:
                await db.execute(sql)
                logger.info("Added column %s.%s", table, column)
        except Exception as e:
            logger.debug("Column migration %s.%s skipped: %s", table, column, e)
    await db.commit()


async def close_db() -> None:
    """Close database connection."""
    global _db
    if _db is not None:
        await _db.close()
        _db = None
