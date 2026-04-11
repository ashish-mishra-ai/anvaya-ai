"""Test fixtures for Anvaya."""

import contextlib
import os
import tempfile

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Must set before any imports
os.environ["ANVAYA_CONFIG"] = "/dev/null"


@pytest_asyncio.fixture
async def client():
    """Create test client with temp database."""
    from src.config import get_config, reset_config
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
    with contextlib.suppress(OSError):
        os.unlink(tmp.name)
