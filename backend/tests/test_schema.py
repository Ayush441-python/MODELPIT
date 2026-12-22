"""Unit tests for the Day 3 Decision schema and safe parser."""

import json

from app.agents.prompt import build_prompt, build_prompt_messages
from app.agents.schema import ALLOWED_TOKENS, safe_parse_decision


def test_valid_buy_decision():
    raw = json.dumps(
        {
            "action": "buy",
            "token": "ETH",
            "percentOfWallet": 15,
            "explanation": "ETH shows steady 24h momentum with strong volume while holding cash.",
        }
    )
    decision, err = safe_parse_decision(raw)
    assert err is None
    assert decision is not None
    assert decision.action == "buy"
    assert decision.token == "ETH"
    assert decision.percentOfWallet == 15.0


def test_valid_hold_decision_zero_percent():
    raw = json.dumps(
        {
            "action": "hold",
            "token": "USDC",
            "percentOfWallet": 0,
            "explanation": "Market conditions are flat, so keeping capital in USDC is prudent.",
        }
    )
    decision, err = safe_parse_decision(raw)
    assert err is None
    assert decision is not None
    assert decision.percentOfWallet == 0.0


def test_rejects_percent_over_25():
    raw = json.dumps(
        {
            "action": "buy",
            "token": "ETH",
            "percentOfWallet": 30,
            "explanation": "Trying to violate the 25 percent max trade rule.",
        }
    )
    decision, err = safe_parse_decision(raw)
    assert decision is None
    assert err is not None
    assert "percentOfWallet" in err


def test_rejects_disallowed_token():
    raw = json.dumps(
        {
            "action": "buy",
            "token": "DOGE",
            "percentOfWallet": 10,
            "explanation": "Buying a token that is not on the Base allowlist.",
        }
    )
    decision, err = safe_parse_decision(raw)
    assert decision is None
    assert err is not None


def test_rejects_short_explanation():
    raw = json.dumps(
        {
            "action": "hold",
            "token": "ETH",
            "percentOfWallet": 0,
            "explanation": "Too short",
        }
    )
    decision, err = safe_parse_decision(raw)
    assert decision is None
    assert err is not None


def test_rejects_malformed_json():
    decision, err = safe_parse_decision("not valid json {oops")
    assert decision is None
    assert err is not None
    assert "Invalid JSON" in err


def test_rejects_extra_fields():
    raw = json.dumps(
        {
            "action": "hold",
            "token": "cbBTC",
            "percentOfWallet": 0,
            "explanation": "Holding cbBTC until trend confirmation appears.",
            "secret_override": True,
        }
    )
    decision, err = safe_parse_decision(raw)
    assert decision is None
    assert err is not None


def test_prompt_contains_structured_data_and_rules():
    snapshot = {"batchId": "snap_1", "tokens": [{"token": "ETH", "priceUsd": 3500.0}]}
    portfolio = {"usdc": 100.0, "balances": {"ETH": 0.0, "cbBTC": 0.0}}
    prompt = build_prompt(snapshot, portfolio)
    assert "max 25% of the wallet per trade" in prompt
    for token in ALLOWED_TOKENS:
        assert token in prompt
    assert '"priceUsd":3500.0' in prompt
    assert '"usdc":100.0' in prompt


def test_prompt_messages_use_langchain_chat_messages():
    snapshot = {"batchId": "snap_1", "tokens": [{"token": "ETH", "priceUsd": 3500.0}]}
    portfolio = {"usdc": 100.0, "balances": {"ETH": 0.0, "cbBTC": 0.0}}
    messages = build_prompt_messages(snapshot, portfolio)
    assert len(messages) == 2
    assert messages[0].type == "system"
    assert messages[1].type == "human"
    assert '"priceUsd":3500.0' in str(messages[1].content)
