"""FastAPI entrypoint for the ModelPit Python backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.data.fetch_prices import save_snapshot
from app.db import SessionLocal, init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("modelpit")


def _scheduled_snapshot_job() -> None:
    db = SessionLocal()
    try:
        batch_id, rows = save_snapshot(db)
        logger.info("Scheduled snapshot saved: batch=%s rows=%d", batch_id, len(rows))
    except Exception:
        logger.exception("Scheduled snapshot job failed")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    init_db()

    scheduler: BackgroundScheduler | None = None
    if settings.enable_scheduler:
        scheduler = BackgroundScheduler(timezone="UTC")
        scheduler.add_job(
            _scheduled_snapshot_job,
            trigger="interval",
            hours=max(1, settings.snapshot_interval_hours),
            id="modelpit_snapshot_cron",
            replace_existing=True,
            max_instances=1,
        )
        scheduler.start()
        logger.info("Snapshot scheduler started (every %dh)", max(1, settings.snapshot_interval_hours))

    try:
        yield
    finally:
        if scheduler is not None and scheduler.running:
            scheduler.shutdown(wait=False)
            logger.info("Snapshot scheduler stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="ModelPit API",
        description="Python backend for ModelPit: price snapshots, AI agent decisions, and paper arena.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(router)

    @application.get("/")
    def root() -> dict[str, str]:
        return {
            "name": "ModelPit API",
            "status": "running",
            "mode": "paper",
            "docs": "/docs",
        }

    return application


app = create_app()
