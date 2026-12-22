from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import httpx
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Snapshot, iso_utc

COINGECKO_SIMPLE_PRICE_URL = "https://api.coingecko.com/api/v3/simple/price"

# Base Season 1 core tokens mapped to CoinGecko IDs.
TOKEN_COINGECKO_IDS: dict[str, str] = {
    "ETH": "ethereum",
    "cbBTC": "coinbase-wrapped-btc",
    "USDC": "usd-coin",
}


def fetch_prices(timeout_seconds: float = 15.0) -> list[dict[str, Any]]:
    """Fetch current USD price, 24h change %, and 24h volume for core tokens.

    Uses CoinGecko's public simple/price API (or Pro header if COINGECKO_API_KEY is set).
    """
    settings = get_settings()
    params = {
        "ids": ",".join(TOKEN_COINGECKO_IDS.values()),
        "vs_currencies": "usd",
        "include_24hr_change": "true",
        "include_24hr_vol": "true",
    }
    headers = {"accept": "application/json"}
    if settings.coingecko_api_key.strip():
        headers["x-cg-pro-api-key"] = settings.coingecko_api_key.strip()

    with httpx.Client(timeout=timeout_seconds) as client:
        response = client.get(COINGECKO_SIMPLE_PRICE_URL, params=params, headers=headers)
        response.raise_for_status()
        payload = response.json()

    return parse_coingecko_payload(payload)


def parse_coingecko_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize CoinGecko JSON response into ModelPit snapshot rows."""
    rows: list[dict[str, Any]] = []
    for symbol, cg_id in TOKEN_COINGECKO_IDS.items():
        data = payload.get(cg_id)
        if not isinstance(data, dict) or "usd" not in data:
            raise ValueError(f"Missing price data for {symbol} ({cg_id}) in market feed response")

        price = float(data["usd"])
        if price <= 0:
            raise ValueError(f"Invalid non-positive price for {symbol}: {price}")

        rows.append(
            {
                "token": symbol,
                "price": price,
                "change_24h": float(data.get("usd_24h_change") or 0.0),
                "volume": float(data.get("usd_24h_vol") or 0.0),
                "source": "coingecko",
            }
        )
    return rows


def save_snapshot(db: Session, rows: list[dict[str, Any]] | None = None) -> tuple[str, list[Snapshot]]:
    """Fetch (if rows not provided) and persist one timestamped snapshot batch."""
    if rows is None:
        rows = fetch_prices()

    batch_id = f"snap_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid4().hex[:6]}"
    captured_at = datetime.now(timezone.utc)

    saved: list[Snapshot] = []
    for row in rows:
        record = Snapshot(
            batch_id=batch_id,
            time=captured_at,
            token=row["token"],
            price=float(row["price"]),
            change_24h=float(row.get("change_24h", 0.0)),
            volume=float(row.get("volume", 0.0)),
            source=str(row.get("source", "coingecko")),
        )
        db.add(record)
        saved.append(record)

    db.commit()
    for record in saved:
        db.refresh(record)

    return batch_id, saved


def get_latest_snapshot_batch(db: Session) -> dict[str, Any] | None:
    """Return the most recent complete snapshot batch structured for AI prompts."""
    latest = db.execute(select(Snapshot).order_by(desc(Snapshot.time), desc(Snapshot.id)).limit(1)).scalar_one_or_none()
    if latest is None:
        return None

    rows = (
        db.execute(select(Snapshot).where(Snapshot.batch_id == latest.batch_id).order_by(Snapshot.token))
        .scalars()
        .all()
    )
    return {
        "batchId": latest.batch_id,
        "timestamp": iso_utc(latest.time),
        "tokens": [
            {
                "token": r.token,
                "priceUsd": round(r.price, 6),
                "change24hPct": round(r.change_24h, 4),
                "volume24hUsd": round(r.volume, 2),
            }
            for r in rows
        ],
    }
