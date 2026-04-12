"""Anvaya — FastAPI application entry point."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.config import get_config
from src.database import close_db, get_db
from src.models import HealthResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("anvaya")


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Startup and shutdown events."""
    # Startup
    logger.info("Starting Anvaya...")
    await get_db()
    logger.info("Database ready")

    # Ensure embedding model is available
    try:
        from src.ai.embeddings import ensure_model_ready

        ready = await ensure_model_ready()
        if ready:
            logger.info("Embedding model ready")
        else:
            logger.warning("Embedding model not available — AI features may be limited")
    except Exception as e:
        logger.warning("Could not initialize embedding model: %s", e)

    yield

    # Shutdown
    logger.info("Shutting down Anvaya...")
    await close_db()
    logger.info("Database closed")


app = FastAPI(
    title="Anvaya",
    version="0.3.2",
    description="Your AI-Powered Second Brain",
    lifespan=lifespan,
)

# CORS middleware
cfg = get_config()
cors_origins = os.environ.get("ANVAYA_CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
from src.api.actions import router as actions_router
from src.api.ai import router as ai_router
from src.api.briefs import router as briefs_router
from src.api.entities import router as entities_router
from src.api.graph import router as graph_router
from src.api.insights import router as insights_router
from src.api.meeting import router as meeting_router
from src.api.notes import router as notes_router
from src.api.objects import router as objects_router
from src.api.people import router as people_router
from src.api.search import router as search_router
from src.api.settings import router as settings_router
from src.api.stats import router as stats_router
from src.api.style import router as style_router
from src.api.threads import router as threads_router
from src.api.triage import router as triage_router

app.include_router(notes_router)
app.include_router(objects_router)
app.include_router(threads_router)
app.include_router(people_router)
app.include_router(triage_router)
app.include_router(search_router)
app.include_router(ai_router)
app.include_router(graph_router)
app.include_router(actions_router)
app.include_router(stats_router)
app.include_router(settings_router)
app.include_router(style_router, prefix="/api/v1")
app.include_router(briefs_router)
app.include_router(entities_router)
app.include_router(insights_router)
app.include_router(meeting_router)

# Auth router (login endpoint)
from fastapi import HTTPException

from src.auth import create_access_token, verify_password
from src.models import LoginRequest, TokenResponse


@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(req: LoginRequest) -> TokenResponse:
    """Authenticate and return JWT token."""
    cfg = get_config()
    if not cfg.auth.password:
        # No password set — return token for anonymous access
        token = create_access_token({"sub": "anonymous"})
        return TokenResponse(access_token=token)
    if not verify_password(req.password, cfg.auth.password):
        raise HTTPException(status_code=401, detail="Invalid password")
    token = create_access_token({"sub": "user"})
    return TokenResponse(access_token=token)


@app.get("/api/v1/health", response_model=HealthResponse)
@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    db_status = "connected"
    embed_status = "ready"
    try:
        db = await get_db()
        await db.execute_fetchall("SELECT 1")
    except Exception:
        db_status = "error"
    return HealthResponse(
        status="ok",
        version="0.3.2",
        database=db_status,
        embeddings=embed_status,
    )


# Serve frontend — SPA with fallback to index.html for client-side routes
_web_dist = Path(__file__).parent.parent / "web" / "dist"
if _web_dist.is_dir():
    from fastapi.responses import FileResponse

    # Mount static assets (JS, CSS, etc.) under /assets
    _assets_dir = _web_dist / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):  # type: ignore[no-untyped-def]
        """Serve static files or fall back to index.html for SPA routes."""
        file_path = _web_dist / full_path
        if full_path and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(
            str(_web_dist / "index.html"),
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )


def cli() -> None:
    """CLI entrypoint — run the Anvaya server."""
    import uvicorn

    cfg = get_config()
    logger.info("Starting Anvaya on %s:%d", cfg.server.host, cfg.server.port)
    uvicorn.run(
        "src.main:app",
        host=cfg.server.host,
        port=cfg.server.port,
        reload=os.environ.get("ANVAYA_DEV", "") == "1",
        log_level="info",
    )


if __name__ == "__main__":
    cli()
