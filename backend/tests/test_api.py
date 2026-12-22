"""Integration tests for FastAPI endpoints and Day 3 decision runner."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agents.runner import run_single_decision
from app.db import Base, get_db
from app.main import create_app


def _make_test_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


def test_waitlist_signup_and_duplicate():
    client, _ = _make_test_client()
    r1 = client.post("/api/waitlist", json={"email": "Player@ModelPit.io"})
    assert r1.status_code == 201
    assert r1.json()["ok"] is True
    assert r1.json()["already_joined"] is False

    r2 = client.post("/api/waitlist", json={"email": "player@modelpit.io"})
    assert r2.status_code == 201
    assert r2.json()["already_joined"] is True

    count_resp = client.get("/api/waitlist/count")
    assert count_resp.status_code == 200
    assert count_resp.json()["count"] == 1


def test_runner_saves_good_decision_and_logs_bad_without_saving():
    client, SessionLocal = _make_test_client()
    db = SessionLocal()
    snapshot = {
        "batchId": "snap_test_1",
        "timestamp": "2026-12-22T12:00:00+00:00",
        "tokens": [
            {"token": "ETH", "priceUsd": 3500.0, "change24hPct": 2.1, "volume24hUsd": 1000000.0},
            {"token": "cbBTC", "priceUsd": 96000.0, "change24hPct": 0.4, "volume24hUsd": 500000.0},
        ],
    }

    good_raw = json.dumps(
        {
            "action": "buy",
            "token": "ETH",
            "percentOfWallet": 10,
            "explanation": "ETH gained 2.1 percent with healthy liquidity; taking a 10 percent starter position.",
        }
    )
    bad_raw = json.dumps(
        {
            "action": "buy",
            "token": "ETH",
            "percentOfWallet": 80,
            "explanation": "Going big beyond the 25 percent limit.",
        }
    )

    good_res = run_single_decision(db, model_id="model-a", snapshot=snapshot, model_fn=lambda _m, _p: good_raw)
    assert good_res["ok"] is True

    bad_res = run_single_decision(db, model_id="model-a", snapshot=snapshot, model_fn=lambda _m, _p: bad_raw)
    assert bad_res["ok"] is False
    assert bad_res["error_type"] == "invalid_decision"

    broken_res = run_single_decision(
        db,
        model_id="model-a",
        snapshot=snapshot,
        model_fn=lambda _m, _p: (_ for _ in ()).throw(RuntimeError("timeout")),
    )
    assert broken_res["ok"] is False
    assert broken_res["error_type"] == "model_call_failed"
    db.close()

    decisions = client.get("/api/admin/decisions").json()
    assert decisions["count"] == 1
    assert decisions["decisions"][0]["action"] == "buy"
    assert decisions["decisions"][0]["percent_of_wallet"] == 10.0

    errors = client.get("/api/admin/errors").json()
    assert errors["count"] == 2
    error_types = {e["error_type"] for e in errors["errors"]}
    assert error_types == {"invalid_decision", "model_call_failed"}


def test_langgraph_logs_missing_snapshot_without_calling_model():
    client, SessionLocal = _make_test_client()
    db = SessionLocal()
    called = False

    def should_not_be_called(_m, _messages):
        nonlocal called
        called = True
        return "{}"

    res = run_single_decision(db, model_id="model-a", snapshot=None, model_fn=should_not_be_called)
    db.close()

    assert called is False
    assert res["ok"] is False
    assert res["error_type"] == "missing_snapshot"
    assert client.get("/api/admin/decisions").json()["count"] == 0
    assert client.get("/api/admin/errors").json()["count"] == 1


def test_langgraph_passes_langchain_messages_to_model():
    _client, SessionLocal = _make_test_client()
    db = SessionLocal()
    captured = {}
    snapshot = {
        "batchId": "snap_lg_1",
        "timestamp": "2026-12-22T12:00:00+00:00",
        "tokens": [{"token": "ETH", "priceUsd": 3500.0, "change24hPct": 0.5, "volume24hUsd": 1000.0}],
    }

    def fake_model(model_id, messages):
        captured["model_id"] = model_id
        captured["types"] = [m.type for m in messages]
        return json.dumps(
            {
                "action": "hold",
                "token": "USDC",
                "percentOfWallet": 0,
                "explanation": "Signals are neutral right now, so holding USDC avoids unnecessary fees.",
            }
        )

    res = run_single_decision(db, model_id="model-a", snapshot=snapshot, model_fn=fake_model)
    db.close()

    assert res["ok"] is True
    assert captured["model_id"] == "model-a"
    assert captured["types"] == ["system", "human"]


def test_default_adapter_uses_groq_gpt_model(monkeypatch):
    from langchain_groq import ChatGroq

    from app.agents.adapter import build_chat_model, resolve_model_provider, resolve_model_version
    from app.config import get_settings

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")
    monkeypatch.delenv("MODELPIT_PRIMARY_PROVIDER", raising=False)
    monkeypatch.delenv("MODELPIT_PRIMARY_MODEL", raising=False)
    get_settings.cache_clear()
    try:
        assert resolve_model_provider("model-a") == "groq"
        assert resolve_model_version("model-a") == "openai/gpt-oss-120b"
        llm = build_chat_model("model-a")
        assert isinstance(llm, ChatGroq)
        assert llm.model_name == "openai/gpt-oss-120b"
    finally:
        get_settings.cache_clear()
