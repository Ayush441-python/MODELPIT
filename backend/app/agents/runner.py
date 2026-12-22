"""Day 3: run one guarded AI decision through the LangGraph workflow."""

from __future__ import annotations

from typing import Any, Callable

from langchain_core.messages import BaseMessage
from sqlalchemy.orm import Session

from app.agents.adapter import ask_model
from app.agents.graph import DEFAULT_PAPER_PORTFOLIO, build_decision_graph


def run_single_decision(
    db: Session,
    model_id: str = "model-a",
    snapshot: dict[str, Any] | None = None,
    portfolio: dict[str, Any] | None = None,
    model_fn: Callable[[str, list[BaseMessage]], str] = ask_model,
) -> dict[str, Any]:
    """Execute one decision cycle via the compiled LangGraph StateGraph.

    Guarantees:
    - Bad JSON or schema-violating responses are logged in `errors` and NEVER saved in `decisions`.
    - API/SDK failures and missing snapshots are logged in `errors`.
    - Valid responses are saved in `decisions` with the snapshot batch ID and pinned model version.
    """
    workflow = build_decision_graph(db=db, model_fn=model_fn)
    final_state = workflow.invoke(
        {
            "model_id": model_id,
            "snapshot": snapshot,
            "portfolio": portfolio if portfolio is not None else DEFAULT_PAPER_PORTFOLIO,
        }
    )
    return final_state["result"]
