from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes.dat import router as dat_router
from app.api.routes.download import router as download_router
from app.api.routes.duplicates import router as duplicates_router
from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.library import router as library_router
from app.api.routes.metadata import router as metadata_router
from app.api.routes.scanner import router as scanner_router
from app.core.config import AppSettings, get_default_config_path, get_default_data_dir, get_settings
from app.core.logging import configure_logging
from app.db.init_db import create_schema, seed_initial_data
from app.db.session import SessionLocal, engine

logger = logging.getLogger("gamerr.bootstrap")


def ensure_runtime_dirs(settings: AppSettings) -> None:
    Path(settings.app.data_dir or get_default_data_dir()).mkdir(parents=True, exist_ok=True)
    if settings.app.log_dir:
        Path(settings.app.log_dir).mkdir(parents=True, exist_ok=True)
    if settings.app.config_path:
        Path(settings.app.config_path).parent.mkdir(parents=True, exist_ok=True)


def get_runtime_root() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def get_frontend_dist_dir() -> Path | None:
    configured = os.getenv("GAMERR_FRONTEND_DIST")
    if configured:
        path = Path(configured)
        return path if path.exists() else None

    candidates = [
        get_runtime_root() / "frontend" / "dist",
        get_runtime_root() / ".." / "frontend" / "dist",
    ]
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.exists():
            return resolved
    return None


def build_app() -> FastAPI:
    settings = get_settings()
    ensure_runtime_dirs(settings)
    configure_logging(settings.app.log_level, settings.app.log_dir)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        logger.info("Starting application lifespan")
        logger.info("Creating database schema")
        create_schema(engine)
        logger.info("Database schema created")
        with SessionLocal() as session:
            logger.info("Seeding initial data")
            seed_initial_data(session, settings)
            logger.info("Initial data seeded")
        yield
        logger.info("Application lifespan shutting down")

    app = FastAPI(
        title=settings.app.name,
        version="0.1.0",
        description="Self-hosted ROM cataloging and management API.",
        lifespan=lifespan,
    )

    app.include_router(dat_router, prefix="/api/v1")
    app.include_router(download_router, prefix="/api/v1")
    app.include_router(duplicates_router, prefix="/api/v1")
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(jobs_router, prefix="/api/v1")
    app.include_router(library_router, prefix="/api/v1")
    app.include_router(metadata_router, prefix="/api/v1")
    app.include_router(scanner_router, prefix="/api/v1")

    frontend_dist = get_frontend_dist_dir()
    if frontend_dist and (frontend_dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")

    @app.get("/")
    def root():
        if frontend_dist and (frontend_dist / "index.html").exists():
            return FileResponse(frontend_dist / "index.html")
        return {
            "name": settings.app.name,
            "status": "ok",
            "config_path": settings.app.config_path or str(get_default_config_path()),
        }

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        if frontend_dist and (frontend_dist / "index.html").exists():
            return FileResponse(frontend_dist / "index.html")
        return JSONResponse(
            status_code=404,
            content={
                "detail": "Frontend build not found",
                "expected_path": str((get_runtime_root() / 'frontend' / 'dist').resolve()),
            },
        )

    return app
