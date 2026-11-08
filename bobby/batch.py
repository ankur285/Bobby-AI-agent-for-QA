"""Run many structured-output requests through the Message Batches API (50% of standard price).

Batches finish asynchronously (usually minutes, at most 24 hours). The batch id is saved to a
state file as soon as it's created, so an interrupted script picks the same batch back up
instead of paying for a second one.
"""

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request
from pydantic import BaseModel, ValidationError

from bobby import config
from bobby.llm import Usage

T = TypeVar("T", bound=BaseModel)

BATCH_DISCOUNT = 0.5


@dataclass
class BatchItem(Generic[T]):
    custom_id: str
    parsed: T | None
    error: str | None
    usage: Usage


def build_params(
    *, model: str, effort: str, system: str, user: str, output_format: type[BaseModel], max_tokens: int = 16000
) -> MessageCreateParamsNonStreaming:
    # The Batch API has no .parse() helper, so the JSON schema is sent directly. Server-side
    # fallbacks aren't supported on batches; a refusal comes back as a per-item error instead.
    return MessageCreateParamsNonStreaming(
        model=model,
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        thinking={"type": "adaptive"},
        output_config={
            "effort": effort,
            "format": {"type": "json_schema", "schema": anthropic.transform_schema(output_format)},
        },
        messages=[{"role": "user", "content": user}],
    )


def submit_or_resume(
    client: anthropic.Anthropic, state_path: Path, requests: dict[str, MessageCreateParamsNonStreaming]
) -> str:
    """Create a batch, or return the id of the unfinished one recorded in state_path."""
    if state_path.exists():
        batch_id = json.loads(state_path.read_text(encoding="utf-8"))["batch_id"]
        print(f"Resuming batch {batch_id} (delete {state_path.name} to start a new one)")
        return batch_id
    batch = client.messages.batches.create(
        requests=[Request(custom_id=cid, params=params) for cid, params in requests.items()]
    )
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({"batch_id": batch.id}), encoding="utf-8")
    print(f"Submitted batch {batch.id} with {len(requests)} requests")
    return batch.id


def wait_for(client: anthropic.Anthropic, batch_id: str, poll_seconds: int = 30) -> None:
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        c = batch.request_counts
        if batch.processing_status == "ended":
            print(f"Batch ended: {c.succeeded} succeeded, {c.errored} errored, {c.expired} expired, {c.canceled} canceled")
            return
        print(f"  {batch.processing_status}: {c.processing} processing, {c.succeeded} done", flush=True)
        time.sleep(poll_seconds)


def _usage(message, model: str) -> Usage:
    u = message.usage
    usage = Usage(
        input_tokens=u.input_tokens or 0,
        output_tokens=u.output_tokens or 0,
        cache_write_tokens=u.cache_creation_input_tokens or 0,
        cache_read_tokens=u.cache_read_input_tokens or 0,
    )
    p = config.prices_for(model)
    usage.cost = BATCH_DISCOUNT * (
        usage.input_tokens * p["input"]
        + usage.output_tokens * p["output"]
        + usage.cache_write_tokens * p["cache_write"]
        + usage.cache_read_tokens * p["cache_read"]
    ) / 1_000_000
    return usage


def collect(client: anthropic.Anthropic, batch_id: str, output_format: type[T], model: str) -> list[BatchItem[T]]:
    """Parse every result. Results arrive in any order, so they're keyed by custom_id."""
    items = []
    for result in client.messages.batches.results(batch_id):
        r = result.result
        if r.type != "succeeded":
            detail = getattr(getattr(r, "error", None), "type", "")
            items.append(BatchItem(result.custom_id, None, f"{r.type} {detail}".strip(), Usage()))
            continue
        msg = r.message
        usage = _usage(msg, model)
        if msg.stop_reason in ("refusal", "max_tokens"):
            items.append(BatchItem(result.custom_id, None, f"stop_reason={msg.stop_reason}", usage))
            continue
        text = next((b.text for b in msg.content if b.type == "text"), "")
        try:
            items.append(BatchItem(result.custom_id, output_format.model_validate_json(text), None, usage))
        except ValidationError as e:
            items.append(BatchItem(result.custom_id, None, f"invalid output: {e.errors()[0]['msg']}", usage))
    return items
