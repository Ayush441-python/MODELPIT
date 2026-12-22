from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.agents.adapter import resolve_model_provider, resolve_model_version
from app.agents.runner import run_single_decision
from app.config import get_settings
from app.data.fetch_prices import get_latest_snapshot_batch, save_snapshot
from app.db import get_db
from app.models import DecisionError, DecisionRecord, Snapshot, WaitlistEntry, iso_utc

logger = logging.getLogger("modelpit.api")
router = APIRouter(prefix="/api")


class WaitlistRequest(BaseModel):
    email: EmailStr


class DecideRequest(BaseModel):
    model_id: str = "model-a"


def _verify_cron_secret(authorization: str | None, x_cron_secret: str | None) -> None:
    """Protect /api/cron/* endpoints when CRON_SECRET is configured."""
    expected = get_settings().cron_secret.strip()
    if not expected:
        return
    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    provided = (x_cron_secret or bearer).strip()
    if provided != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing cron secret",
        )


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    waitlist_count = db.scalar(select(func.count(WaitlistEntry.id))) or 0
    snapshot_count = db.scalar(select(func.count(Snapshot.id))) or 0
    batch_count = db.scalar(select(func.count(func.distinct(Snapshot.batch_id)))) or 0
    decision_count = db.scalar(select(func.count(DecisionRecord.id))) or 0
    error_count = db.scalar(select(func.count(DecisionError.id))) or 0

    provider = resolve_model_provider("model-a")
    key_configured = (
        bool(settings.groq_api_key.strip())
        if provider == "groq"
        else bool(settings.openai_api_key.strip())
    )

    return {
        "status": "ok",
        "service": "modelpit-backend",
        "mode": "paper",
        "database_backend": "sqlite" if settings.effective_database_url.startswith("sqlite") else "postgresql",
        "scheduler_enabled": settings.enable_scheduler,
        "snapshot_interval_hours": settings.snapshot_interval_hours,
        "primary_model": {
            "id": "model-a",
            "provider": provider,
            "version": resolve_model_version("model-a"),
            "api_key_configured": key_configured,
        },
        "counts": {
            "waitlist": waitlist_count,
            "snapshot_rows": snapshot_count,
            "snapshot_batches": batch_count,
            "valid_decisions": decision_count,
            "logged_errors": error_count,
        },
    }


# ---------------------------------------------------------------------------
# Day 1: Waitlist
# ---------------------------------------------------------------------------
@router.post("/waitlist", status_code=status.HTTP_201_CREATED)
def join_waitlist(payload: WaitlistRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    email = payload.email.strip().lower()
    existing = db.execute(select(WaitlistEntry).where(WaitlistEntry.email == email)).scalar_one_or_none()
    if existing is not None:
        return {
            "ok": True,
            "already_joined": True,
            "message": "You are already on the ModelPit waitlist.",
            "email": existing.email,
        }

    entry = WaitlistEntry(email=email)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {
        "ok": True,
        "already_joined": False,
        "message": "Added to the ModelPit waitlist. Can you beat the AI?",
        "email": entry.email,
    }


@router.get("/waitlist/count")
def waitlist_count(db: Session = Depends(get_db)) -> dict[str, int]:
    count = db.scalar(select(func.count(WaitlistEntry.id))) or 0
    return {"count": count}


# ---------------------------------------------------------------------------
# Day 2: Market price feed & snapshots
# ---------------------------------------------------------------------------
@router.api_route("/cron/snapshot", methods=["GET", "POST"])
def cron_snapshot(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _verify_cron_secret(authorization, x_cron_secret)
    try:
        batch_id, saved = save_snapshot(db)
    except Exception as exc:
        logger.exception("Failed to fetch/save snapshot")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Market snapshot failed: {exc}",
        ) from exc

    return {
        "ok": True,
        "batch_id": batch_id,
        "saved": len(saved),
        "rows": [
            {
                "id": r.id,
                "batch_id": r.batch_id,
                "time": iso_utc(r.time),
                "token": r.token,
                "price": r.price,
                "change_24h": r.change_24h,
                "volume": r.volume,
                "source": r.source,
            }
            for r in saved
        ],
    }


@router.get("/admin/snapshots")
def list_snapshots(
    limit: int = Query(default=60, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        db.execute(select(Snapshot).order_by(desc(Snapshot.time), desc(Snapshot.id)).limit(limit))
        .scalars()
        .all()
    )
    batch_count = db.scalar(select(func.count(func.distinct(Snapshot.batch_id)))) or 0
    return {
        "batch_count": batch_count,
        "latest_batch": get_latest_snapshot_batch(db),
        "rows": [
            {
                "id": r.id,
                "batch_id": r.batch_id,
                "time": iso_utc(r.time),
                "token": r.token,
                "price": r.price,
                "change_24h": r.change_24h,
                "volume": r.volume,
                "source": r.source,
            }
            for r in rows
        ],
    }


# ---------------------------------------------------------------------------
# Day 3: First AI decision + validation & error log
# ---------------------------------------------------------------------------
@router.post("/agents/decide")
def trigger_decision(
    payload: DecideRequest | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    model_id = payload.model_id if payload else "model-a"
    result = run_single_decision(db=db, model_id=model_id)
    if not result["ok"]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=result)
    return result


@router.get("/admin/decisions")
def list_decisions(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    decisions = (
        db.execute(select(DecisionRecord).order_by(desc(DecisionRecord.created_at), desc(DecisionRecord.id)).limit(limit))
        .scalars()
        .all()
    )
    return {
        "count": len(decisions),
        "decisions": [
            {
                "id": d.id,
                "model_id": d.model_id,
                "model_version": d.model_version,
                "snapshot_batch_id": d.snapshot_batch_id,
                "action": d.action,
                "token": d.token,
                "percent_of_wallet": d.percent_of_wallet,
                "explanation": d.explanation,
                "latency_ms": d.latency_ms,
                "is_paper": d.is_paper,
                "created_at": iso_utc(d.created_at),
            }
            for d in decisions
        ],
    }


@router.get("/admin/errors")
def list_errors(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    errors = (
        db.execute(select(DecisionError).order_by(desc(DecisionError.created_at), desc(DecisionError.id)).limit(limit))
        .scalars()
        .all()
    )
    return {
        "count": len(errors),
        "errors": [
            {
                "id": e.id,
                "model_id": e.model_id,
                "snapshot_batch_id": e.snapshot_batch_id,
                "error_type": e.error_type,
                "message": e.message,
                "raw_response": e.raw_response,
                "latency_ms": e.latency_ms,
                "created_at": iso_utc(e.created_at),
            }
            for e in errors
        ],
    }
