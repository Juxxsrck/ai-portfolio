"""Provider-agnostic structured output.

LLM_PROVIDER=ollama (default, free, local) or claude.
Both paths return a validated Pydantic instance of the requested schema.
"""
from __future__ import annotations

import os
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")


class LLMError(RuntimeError):
    pass


def structured(system: str, user: str, schema: type[T], provider: str | None = None) -> T:
    provider = (provider or PROVIDER).lower()
    if provider == "claude":
        return _claude(system, user, schema)
    if provider == "ollama":
        return _ollama(system, user, schema)
    raise LLMError(f"Unknown provider: {provider}")


def model_name(provider: str | None = None) -> str:
    return CLAUDE_MODEL if (provider or PROVIDER).lower() == "claude" else OLLAMA_MODEL


def _claude(system: str, user: str, schema: type[T]) -> T:
    import anthropic

    client = anthropic.Anthropic()
    resp = client.beta.messages.parse(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_format=schema,
        output_config={"effort": "low"},  # classification/extraction: low effort is enough
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason == "refusal":
        raise LLMError("Model declined the request")
    if resp.parsed_output is None:
        raise LLMError(f"No structured output (stop_reason={resp.stop_reason})")
    return resp.parsed_output


def _ollama(system: str, user: str, schema: type[T]) -> T:
    import ollama

    resp = ollama.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        format=schema.model_json_schema(),
        think=False,
        options={"temperature": 0},
    )
    try:
        return schema.model_validate_json(resp.message.content)
    except Exception as exc:  # pydantic.ValidationError or bad JSON
        raise LLMError(f"Invalid JSON from {OLLAMA_MODEL}: {exc}") from exc
