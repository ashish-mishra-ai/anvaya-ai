"""Test fixtures for Anvaya."""

import asyncio
import os
import tempfile

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Must set before any imports
os.environ["ANVAYA_CONFIG"] = "/dev/null"


@pytest_asyncio.fixture
async def client():
    """Create test client with temp database."""
    from src.config import reset_config, get_config
    from src.database import close_db, get_db, init_db

    reset_config()
    cfg = get_config()

    # Use temp DB
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    cfg.data.db_path = tmp.name
    cfg.auth.password = ""  # No auth for tests

    # Explicitly initialize DB with full schema + migrations
    db = await get_db()
    await init_db(db)

    from src.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await close_db()
    try:
        os.unlink(tmp.name)
    except OSError:
        pass
