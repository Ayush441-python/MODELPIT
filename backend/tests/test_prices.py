"""Unit tests for Day 2 price parsing and snapshot persistence."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.data.fetch_prices import get_latest_snapshot_batch, parse_coingecko_payload, save_snapshot
from app.db import Base


def _make_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_parse_coingecko_payload_valid():
    payload = {
        "ethereum": {"usd": 3421.5, "usd_24h_change": 2.34, "usd_24h_vol": 1234567890},
        "coinbase-wrapped-btc": {"usd": 96500.1, "usd_24h_change": -0.85, "usd_24h_vol": 98765432},
        "usd-coin": {"usd": 1.0, "usd_24h_change": 0.01, "usd_24h_vol": 55555555},
    }
    rows = parse_coingecko_payload(payload)
    assert len(rows) == 3
    by_token = {r["token"]: r for r in rows}
    assert by_token["ETH"]["price"] == 3421.5
    assert by_token["cbBTC"]["change_24h"] == -0.85
    assert by_token["USDC"]["price"] == 1.0


def test_parse_coingecko_payload_missing_token_raises():
    with pytest.raises(ValueError, match="cbBTC"):
        parse_coingecko_payload(
            {
                "ethereum": {"usd": 3400.0},
                "usd-coin": {"usd": 1.0},
            }
        )


def test_save_multiple_snapshots_and_get_latest():
    db = _make_session()
    rows_1 = [
        {"token": "ETH", "price": 3400.0, "change_24h": 1.0, "volume": 1000.0},
        {"token": "cbBTC", "price": 95000.0, "change_24h": 0.5, "volume": 2000.0},
        {"token": "USDC", "price": 1.0, "change_24h": 0.0, "volume": 500.0},
    ]
    rows_2 = [
        {"token": "ETH", "price": 3450.0, "change_24h": 1.5, "volume": 1100.0},
        {"token": "cbBTC", "price": 95200.0, "change_24h": 0.7, "volume": 2100.0},
        {"token": "USDC", "price": 1.0, "change_24h": 0.0, "volume": 510.0},
    ]
    batch_1, saved_1 = save_snapshot(db, rows=rows_1)
    batch_2, saved_2 = save_snapshot(db, rows=rows_2)
    assert batch_1 != batch_2
    assert len(saved_1) == 3
    assert len(saved_2) == 3

    latest = get_latest_snapshot_batch(db)
    assert latest is not None
    assert latest["batchId"] == batch_2
    eth = next(t for t in latest["tokens"] if t["token"] == "ETH")
    assert eth["priceUsd"] == 3450.0
    db.close()
