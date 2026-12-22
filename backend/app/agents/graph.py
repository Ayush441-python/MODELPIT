"""Day 3: LangGraph StateGraph orchestrating the AI decision pipeline.

Flow:
  load_context
      ├── (missing snapshot) ──────────────────────► log_error ──► END
      └── (ok) ► build_prompt ► call_model
                                    ├── (error) ───► log_error ──► END
                                    └── (ok) ► validate_decision
                                                  ├── (invalid) ─► log_error ──► END
                                                  └── (valid) ───► save_decision ──► END
"""

from __future__ import annotations

import time
from typing import Any, Callable, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.adapter import ask_model, resolve_model_version
from app.agents.prompt import build_prompt_messages
from app.agents.schema import Decision, safe_parse_decision
from app.data.fetch_prices import get_latest_snapshot_batch
from app.models import DecisionError, DecisionRecord, iso_utc

DEFAULT_PAPER_PORTFOLIO: dict[str, Any] = {
    "mode": "paper",
    "usdc": 100.0,
    "balances": {"ETH": 0.0, "cbBTC": 0.0},
}


class DecisionState(TypedDict, total=False):
    model_id: str
    snapshot: dict[str, Any] | None
    batch_id: str | None
    portfolio: dict[str, Any]
    messages: list[BaseMessage]
    raw_response: str | None
    latency_ms: int
    decision: Decision | None
    error_type: str | None
    error_message: str | None
    result: dict[str, Any]


def build_decision_graph(
    db: Session,
    model_fn: Callable[[str, list[BaseMessage]], str] = ask_model,
):
    """Compile a LangGraph workflow for one guarded AI decision cycle."""

    def load_context(state: DecisionState) -> DecisionState:
        snapshot = state.get("snapshot")
        if snapshot is None:
            snapshot = get_latest_snapshot_batch(db)
        if snapshot is None:
            return {
                "snapshot": None,
                "batch_id": None,
                "error_type": "missing_snapshot",
                "error_message": "No market snapshot found in database. Run /api/cron/snapshot first.",
                "latency_ms": 0,
            }
        portfolio = state.get("portfolio") or DEFAULT_PAPER_PORTFOLIO
        return {
            "snapshot": snapshot,
            "batch_id": str(snapshot.get("batchId", "unknown")),
            "portfolio": portfolio,
        }

    def build_prompt_node(state: DecisionState) -> DecisionState:
        messages = build_prompt_messages(state["snapshot"] or {}, state["portfolio"])
        return {"messages": messages}

    def call_model_node(state: DecisionState) -> DecisionState:
        started = time.perf_counter()
        try:
            raw_response = model_fn(state["model_id"], state["messages"])
            latency_ms = int((time.perf_counter() - started) * 1000)
            return {"raw_response": raw_response, "latency_ms": latency_ms}
        except Exception as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return {
                "raw_response": None,
                "latency_ms": latency_ms,
                "error_type": "model_call_failed",
                "error_message": str(exc),
            }

    def validate_decision_node(state: DecisionState) -> DecisionState:
        raw_response = state.get("raw_response") or ""
        decision, error_message = safe_parse_decision(raw_response)
        if decision is None:
            return {
                "decision": None,
                "error_type": "invalid_decision",
                "error_message": error_message or "Unknown schema validation error",
            }
        return {"decision": decision, "error_type": None, "error_message": None}

    def save_decision_node(state: DecisionState) -> DecisionState:
        decision = state["decision"]
        assert decision is not None
        record = DecisionRecord(
            model_id=state["model_id"],
            model_version=resolve_model_version(state["model_id"]),
            snapshot_batch_id=state.get("batch_id") or "unknown",
            action=decision.action,
            token=decision.token,
            percent_of_wallet=decision.percentOfWallet,
            explanation=decision.explanation,
            raw_response=state.get("raw_response") or "",
            latency_ms=state.get("latency_ms", 0),
            is_paper=True,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return {
            "result": {
                "ok": True,
                "decision": {
                    "id": record.id,
                    "model_id": record.model_id,
                    "model_version": record.model_version,
                    "snapshot_batch_id": record.snapshot_batch_id,
                    "action": record.action,
                    "token": record.token,
                    "percent_of_wallet": record.percent_of_wallet,
                    "explanation": record.explanation,
                    "latency_ms": record.latency_ms,
                    "is_paper": record.is_paper,
                    "created_at": iso_utc(record.created_at),
                },
            }
        }

    def log_error_node(state: DecisionState) -> DecisionState:
        err = DecisionError(
            model_id=state["model_id"],
            snapshot_batch_id=state.get("batch_id"),
            error_type=state.get("error_type") or "unknown_error",
            message=state.get("error_message") or "Unknown error",
            raw_response=state.get("raw_response"),
            latency_ms=state.get("latency_ms", 0),
        )
        db.add(err)
        db.commit()
        db.refresh(err)
        payload: dict[str, Any] = {
            "ok": False,
            "error_id": err.id,
            "error_type": err.error_type,
            "message": err.message,
        }
        if state.get("latency_ms") is not None:
            payload["latency_ms"] = err.latency_ms
        if err.raw_response is not None:
            payload["raw_response"] = err.raw_response
        return {"result": payload}

    def route_after_context(state: DecisionState) -> Literal["build_prompt", "log_error"]:
        return "log_error" if state.get("error_type") else "build_prompt"

    def route_after_model(state: DecisionState) -> Literal["validate_decision", "log_error"]:
        return "log_error" if state.get("error_type") else "validate_decision"

    def route_after_validation(state: DecisionState) -> Literal["save_decision", "log_error"]:
        return "save_decision" if state.get("decision") is not None else "log_error"

    graph = StateGraph(DecisionState)
    graph.add_node("load_context", load_context)
    graph.add_node("build_prompt", build_prompt_node)
    graph.add_node("call_model", call_model_node)
    graph.add_node("validate_decision", validate_decision_node)
    graph.add_node("save_decision", save_decision_node)
    graph.add_node("log_error", log_error_node)

    graph.add_edge(START, "load_context")
    graph.add_conditional_edges("load_context", route_after_context)
    graph.add_edge("build_prompt", "call_model")
    graph.add_conditional_edges("call_model", route_after_model)
    graph.add_conditional_edges("validate_decision", route_after_validation)
    graph.add_edge("save_decision", END)
    graph.add_edge("log_error", END)

    return graph.compile()
