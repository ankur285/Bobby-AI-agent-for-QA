"""Thin wrapper around the Claude API for structured (Pydantic) outputs, with usage tracking."""

from dataclasses import dataclass
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from bobby import config

T = TypeVar("T", bound=BaseModel)

# Models that support the server-side refusal fallback.
_FALLBACK_MODELS = ("claude-opus-5", "claude-fable-5", "claude-sonnet-5-5")


class LLMError(Exception):
    pass


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    cost: float = 0.0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.cache_write_tokens += other.cache_write_tokens
        self.cache_read_tokens += other.cache_read_tokens
        self.cost += other.cost

    def cost_usd(self) -> float:
        return self.cost


def _usage_from(response, model: str) -> Usage:
    u = response.usage
    usage = Usage(
        input_tokens=u.input_tokens or 0,
        output_tokens=u.output_tokens or 0,
        cache_write_tokens=u.cache_creation_input_tokens or 0,
        cache_read_tokens=u.cache_read_input_tokens or 0,
    )
    p = config.prices_for(model)
    usage.cost = (
        usage.input_tokens * p["input"]
        + usage.output_tokens * p["output"]
        + usage.cache_write_tokens * p["cache_write"]
        + usage.cache_read_tokens * p["cache_read"]
    ) / 1_000_000
    return usage


def structured_call(
    client: anthropic.Anthropic,
    *,
    model: str,
    effort: str,
    system: str,
    user: str,
    output_format: type[T],
    max_tokens: int = 16000,
) -> tuple[T, Usage]:
    """One request that returns a validated Pydantic object.

    The system prompt carries an explicit cache breakpoint: it holds the large, identical-every-call
    content (instructions + KB), so repeat calls read it from cache at ~10% of the input price.
    """
    kwargs = {}
    if model.startswith(_FALLBACK_MODELS):
        kwargs = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

    response = client.beta.messages.parse(
        model=model,
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        messages=[{"role": "user", "content": user}],
        output_format=output_format,
        **kwargs,
    )
    usage = _usage_from(response, model)
    request = response._request_id
    if response.stop_reason == "refusal":
        raise LLMError(f"model refused (request {request})")
    if response.stop_reason == "max_tokens":
        raise LLMError(f"hit max_tokens (request {request})")
    if response.parsed_output is None:
        raise LLMError(f"no parsed output (request {request})")
    return response.parsed_output, usage
