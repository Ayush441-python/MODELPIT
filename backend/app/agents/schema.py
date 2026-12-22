from __future__ import annotations

import json
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

ALLOWED_TOKENS = ("ETH", "cbBTC", "USDC")

TokenSymbol = Literal["ETH", "cbBTC", "USDC"]
TradeAction = Literal["buy", "sell", "hold"]


class Decision(BaseModel):
    """Exact decision shape every AI must return.

    Enforces outside the prompt:
    - action in {"buy", "sell", "hold"}
    - token in ALLOWED_TOKENS
    - 0 <= percentOfWallet <= 25 (max 25% per trade)
    - 10 <= len(explanation) <= 400
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    action: TradeAction
    token: TokenSymbol
    percentOfWallet: float = Field(ge=0.0, le=25.0)
    explanation: str = Field(min_length=10, max_length=400)

    @field_validator("percentOfWallet")
    @classmethod
    def check_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("percentOfWallet must be a finite number")
        return value

    @field_validator("explanation")
    @classmethod
    def strip_explanation(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("explanation must be at least 10 characters after trimming")
        if len(cleaned) > 400:
            raise ValueError("explanation must be at most 400 characters")
        return cleaned


def safe_parse_decision(raw: str) -> tuple[Decision | None, str | None]:
    """Parse and validate a raw model string without throwing.

    Returns (decision, None) on success or (None, error_message) on failure.
    Bad answers are rejected and never executed.
    """
    if not isinstance(raw, str) or not raw.strip():
        return None, "Model returned an empty response"

    text = raw.strip()
    # Allow models that accidentally wrap JSON in a single markdown fence to be caught strictly?
    # Better to strip nothing unexpected? Actually, strict JSON matches PDF:
    # `Decision.safeParse(JSON.parse(raw))`
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON: {exc.msg} at line {exc.lineno} col {exc.colno}"

    if not isinstance(payload, dict):
        return None, "Decision JSON must be an object"

    try:
        decision = Decision.model_validate(payload)
    except ValidationError as exc:
        return None, f"Schema validation failed: {exc.errors()}"

    return decision, None
