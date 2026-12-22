"""Day 3: identical structured prompt built with LangChain ChatPromptTemplate."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate

from app.agents.schema import ALLOWED_TOKENS

SYSTEM_INSTRUCTION = (
    "You are a disciplined spot trading agent in ModelPit, a public paper-trading "
    "benchmark on Base. Never invent tokens or exceed the 25% trade limit. "
    "Respond with a single valid JSON object only."
)

HUMAN_TEMPLATE = (
    "You are trading in ModelPit, a public experiment on Base.\n"
    "Rules: spot only, max 25% of the wallet per trade, only these tokens: {allowed_tokens}.\n"
    "Market snapshot: {snapshot_json}\n"
    "Your portfolio: {portfolio_json}\n"
    "Answer ONLY with JSON:\n"
    '{{"action":"buy|sell|hold","token":"...","percentOfWallet":0-25,"explanation":"one or two sentences"}}'
)

DECISION_PROMPT_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_INSTRUCTION),
        ("human", HUMAN_TEMPLATE),
    ]
)


def build_prompt_messages(snapshot: dict[str, Any], portfolio: dict[str, Any]) -> list[BaseMessage]:
    """Render standardized LangChain chat messages using ONLY structured system data.

    Never inject raw social posts, user text, or web pages into this prompt.
    """
    return DECISION_PROMPT_TEMPLATE.format_messages(
        allowed_tokens=", ".join(ALLOWED_TOKENS),
        snapshot_json=json.dumps(snapshot, separators=(",", ":")),
        portfolio_json=json.dumps(portfolio, separators=(",", ":")),
    )


def build_prompt(snapshot: dict[str, Any], portfolio: dict[str, Any]) -> str:
    """Render the standardized human prompt text via LangChain's ChatPromptTemplate."""
    messages = build_prompt_messages(snapshot, portfolio)
    return str(messages[-1].content)
