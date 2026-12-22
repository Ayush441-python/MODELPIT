"""Day 3: model adapter backed by LangChain (default: Groq-hosted GPT model)."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from app.agents.prompt import SYSTEM_INSTRUCTION
from app.config import get_settings


class ModelConfigError(RuntimeError):
    """Raised when a model provider API key or configuration is missing."""


# Day 3 uses one primary pinned model ("model-a"). Day 4 adds the remaining 3 adapters.
def resolve_model_provider(model_id: str) -> str:
    """Return the configured provider for an arena slot."""
    settings = get_settings()
    if model_id == "model-a":
        return settings.modelpit_primary_provider.strip().lower()
    return settings.modelpit_primary_provider.strip().lower()


def resolve_model_version(model_id: str) -> str:
    """Map logical arena slot IDs (e.g. 'model-a') to pinned provider model versions."""
    settings = get_settings()
    if model_id == "model-a":
        return settings.modelpit_primary_model
    return model_id


def build_chat_model(model_id: str) -> BaseChatModel:
    """Instantiate a pinned LangChain chat model (ChatGroq by default for GPT-OSS on Groq)."""
    settings = get_settings()
    provider = resolve_model_provider(model_id)
    model_version = resolve_model_version(model_id)

    if provider == "groq":
        api_key = settings.groq_api_key.strip()
        if not api_key:
            raise ModelConfigError(
                "GROQ_API_KEY is not set in .env. Add your Groq key before running live AI decisions."
            )
        return ChatGroq(
            model=model_version,
            api_key=api_key,
            temperature=0.2,
            timeout=30.0,
            max_retries=2,
            model_kwargs={"response_format": {"type": "json_object"}},
        )

    if provider == "openai":
        api_key = settings.openai_api_key.strip()
        if not api_key:
            raise ModelConfigError(
                "OPENAI_API_KEY is not set in .env. Add your key before running live AI decisions."
            )
        return ChatOpenAI(
            model=model_version,
            api_key=api_key,
            temperature=0.2,
            timeout=30.0,
            model_kwargs={"response_format": {"type": "json_object"}},
        )

    raise ModelConfigError(
        f"Unsupported MODELPIT_PRIMARY_PROVIDER '{provider}'. Expected 'groq' or 'openai'."
    )


def _extract_text_content(content: object) -> str:
    """Normalize LangChain AIMessage.content (str or block list) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "".join(parts)
    return str(content or "")


def ask_model(model_id: str, prompt: str | list[BaseMessage]) -> str:
    """Invoke the configured model via LangChain and return the raw text response.

    Returns the raw string so the LangGraph validation node checks it strictly
    with `safe_parse_decision()` and logs any bad output without executing it.
    """
    llm = build_chat_model(model_id)
    messages: list[BaseMessage]
    if isinstance(prompt, list):
        messages = prompt
    else:
        messages = [
            SystemMessage(content=SYSTEM_INSTRUCTION),
            HumanMessage(content=prompt),
        ]

    response = llm.invoke(messages)
    return _extract_text_content(response.content)
