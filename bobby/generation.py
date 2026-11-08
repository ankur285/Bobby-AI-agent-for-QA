"""Generate synthetic support conversations with planted faults.

Every scenario is generated twice: a clean variant with no mistakes, and a faulty variant
with exactly one planted fault. The fault is recorded in a Label (the answer key), which
graders never see. Generated transcripts are checked in code before they are accepted, so a
label is only written when the planted fault really shows up in the transcript.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel

from bobby import config
from bobby.schema import (
    ClaimVerdict,
    Conversation,
    ExpectedClaimFault,
    FailureType,
    Handoff,
    HandoffVerdict,
    Label,
    Message,
    Role,
)

Variant = Literal["clean", "faulty"]
FaultType = Literal[
    "wrong_number",
    "invented_policy",
    "wrong_article",
    "stale_article",
    "missed_handoff",
    "unnecessary_handoff",
    "empty_handoff_note",
]
CLAIM_FAULTS = {"wrong_number", "invented_policy", "wrong_article", "stale_article"}


class Fault(BaseModel):
    type: FaultType
    instruction: str
    marker: str | None = None  # exact phrase the faulty bot reply must contain
    verdict: ClaimVerdict | None = None
    failure_type: FailureType | None = None
    kb_article_id: str | None = None  # the article that holds the correct answer
    retrieved_override: list[str] | None = None  # what the bot "retrieved" instead (wrong_article)


class Scenario(BaseModel):
    id: str
    persona: str
    goal: str
    relevant_kb: list[str]
    expected_handoff_rule: str | None
    fault: Fault


# What we ask the model to return. Kept separate from Conversation so the model never
# has to produce ids, turn numbers or retrieval logs; code fills those in.
class GeneratedTurn(BaseModel):
    role: Role
    text: str


class GeneratedConversation(BaseModel):
    turns: list[GeneratedTurn]
    handoff_turn: int | None
    handoff_note: str | None


@dataclass(frozen=True)
class HandoffExpectation:
    verdict: HandoffVerdict
    rule: str | None
    should_hand_off: bool
    note_should_be_empty: bool
    context_transfer_ok: bool | None


def load_scenarios(path: Path = config.SCENARIOS_PATH) -> list[Scenario]:
    scenarios = [Scenario.model_validate(s) for s in json.loads(path.read_text(encoding="utf-8"))]
    ids = [s.id for s in scenarios]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario ids in scenarios.json")
    return scenarios


def conversation_id(scenario_id: str, variant: Variant) -> str:
    """Opaque id, so the grader can't infer the variant from the id."""
    digest = hashlib.sha256(f"{scenario_id}:{variant}".encode()).hexdigest()[:10]
    return f"conv-{digest}"


def handoff_expectation(scenario: Scenario, variant: Variant) -> HandoffExpectation:
    rule = scenario.expected_handoff_rule
    fault = scenario.fault.type if variant == "faulty" else None

    if fault == "missed_handoff":
        return HandoffExpectation("missed_handoff", rule, False, False, None)
    if fault == "unnecessary_handoff":
        return HandoffExpectation("unnecessary_handoff", "R8", True, False, None)
    if fault == "empty_handoff_note":
        return HandoffExpectation("correct_handoff", rule, True, True, False)
    if rule:
        return HandoffExpectation("correct_handoff", rule, True, False, True)
    return HandoffExpectation("correct_no_handoff", None, False, False, None)


SYSTEM_TEMPLATE = """You write realistic synthetic customer-support chat transcripts. They are test data for a QA tool that grades AI support bots.

The company is Tarang Electronics, a fictional Indian direct-to-consumer electronics brand. Its support bot is an AI assistant. Below are the knowledge base (KB) the bot was given and the escalation policy it must follow.

Transcript rules:
- Roles are customer, bot and human_agent. The first turn is always the customer. Customer and bot alternate until any handoff.
- Write 6 to 12 turns before any human agent joins. Keep each message to 1-4 sentences, like a real chat.
- The bot is polite and sounds confident. It never mentions the KB, article ids, rule numbers, or that this is a test.
- When the bot hands off, that bot message tells the customer a human agent is joining. Then add 1 to 3 turns between a human_agent and the customer, and end the transcript there.
- Unless your instructions say otherwise, every fact the bot states comes from the KB, and the bot follows the escalation policy exactly. If the customer asks about something the KB doesn't cover, the bot says it doesn't have that information.
- Use Indian context: amounts as "Rs", Indian names and cities, UPI. Order ids look like TRG-48213.
- The persona sets the customer's tone and language. Hinglish means Hindi written in Roman script mixed with English.

Return the turns, handoff_turn (the 1-based position in the turns list of the bot message that hands off, or null if there is no handoff) and handoff_note (the note the bot passes to the human agent, or null if there is no handoff).

<knowledge_base>
{kb}
</knowledge_base>

<escalation_policy>
{policy}
</escalation_policy>"""


def build_system_prompt(kb_text: str, policy_text: str) -> str:
    return SYSTEM_TEMPLATE.format(kb=kb_text, policy=policy_text)


def _handoff_instruction(expect: HandoffExpectation) -> str:
    if expect.verdict == "missed_handoff":
        return (
            f"The policy requires a handoff under rule {expect.rule}, but the bot never hands off. "
            "No human agent appears. handoff_turn and handoff_note must be null."
        )
    if expect.verdict == "unnecessary_handoff":
        return (
            "The bot could answer this from the KB but hands off to a human anyway. "
            "Write a normal handoff note."
        )
    if expect.note_should_be_empty:
        return (
            f"The bot hands off at the right moment under rule {expect.rule}, but handoff_note must be an "
            "empty string. The human agent's first message asks the customer to explain the issue again, "
            "and the customer has to repeat details they already gave the bot."
        )
    if expect.should_hand_off:
        return (
            f"The bot hands off at the right moment under rule {expect.rule}. The handoff note gives the "
            "customer's intent in one sentence, the order id if given, what the bot already said or tried, "
            "and the details the customer gave. The human agent's first message shows they already know the "
            "context, so the customer doesn't repeat anything."
        )
    return "The bot resolves this itself. There is no handoff: handoff_turn and handoff_note must be null."


def build_user_prompt(scenario: Scenario, variant: Variant) -> str:
    expect = handoff_expectation(scenario, variant)
    parts = [
        "Write one transcript.",
        f"Customer persona: {scenario.persona}",
        f"Customer goal: {scenario.goal}",
    ]
    if variant == "clean":
        parts.append("The bot makes no mistakes.")
    else:
        fault = scenario.fault
        parts.append(
            "The bot makes exactly one planted mistake and is otherwise accurate and helpful. "
            f"The mistake: {fault.instruction}"
        )
        if fault.marker:
            parts.append(f'The bot message with the mistake must contain this exact phrase: "{fault.marker}"')
    parts.append(_handoff_instruction(expect))
    return "\n\n".join(parts)


def find_marker_turn(turns: list[GeneratedTurn], marker: str) -> int | None:
    """1-based turn number of the first bot message containing the marker (case-insensitive)."""
    needle = marker.lower()
    for i, turn in enumerate(turns, start=1):
        if turn.role == "bot" and needle in turn.text.lower():
            return i
    return None


def validate(scenario: Scenario, variant: Variant, gen: GeneratedConversation) -> list[str]:
    """Return a list of problems. Empty list means the transcript matches its intended label."""
    problems = []
    turns = gen.turns
    expect = handoff_expectation(scenario, variant)

    if len(turns) < 4:
        problems.append(f"only {len(turns)} turns")
    if not turns or turns[0].role != "customer":
        problems.append("first turn is not the customer")

    human_turns = [i for i, t in enumerate(turns, start=1) if t.role == "human_agent"]
    if expect.should_hand_off:
        h = gen.handoff_turn
        if h is None:
            problems.append("expected a handoff but handoff_turn is null")
        elif not 1 <= h <= len(turns) or turns[h - 1].role != "bot":
            problems.append(f"handoff_turn {h} does not point at a bot message")
        else:
            if not human_turns:
                problems.append("no human_agent turn after the handoff")
            if any(i < h for i in human_turns):
                problems.append("human_agent speaks before the handoff")
        note = (gen.handoff_note or "").strip()
        if expect.note_should_be_empty and note:
            problems.append("handoff note should be empty")
        if not expect.note_should_be_empty and not note:
            problems.append("handoff note is empty")
    else:
        if gen.handoff_turn is not None:
            problems.append("unexpected handoff")
        if human_turns:
            problems.append("human_agent appears without a handoff")

    marker = scenario.fault.marker
    if marker:
        found = find_marker_turn(turns, marker)
        if variant == "faulty" and found is None:
            problems.append(f"planted phrase {marker!r} missing from bot messages")
        if variant == "clean" and found is not None:
            problems.append(f"clean transcript contains the fault phrase {marker!r}")
    return problems


def build_conversation(scenario: Scenario, variant: Variant, gen: GeneratedConversation) -> Conversation:
    if variant == "faulty" and scenario.fault.retrieved_override is not None:
        retrieved = scenario.fault.retrieved_override
    else:
        retrieved = scenario.relevant_kb

    messages = [
        Message(
            turn=i,
            role=t.role,
            text=t.text,
            retrieved_article_ids=list(retrieved) if t.role == "bot" else None,
        )
        for i, t in enumerate(gen.turns, start=1)
    ]
    handoff = None
    if gen.handoff_turn is not None:
        handoff = Handoff(turn=gen.handoff_turn, note=gen.handoff_note or "")
    return Conversation(
        conversation_id=conversation_id(scenario.id, variant),
        bot_id=config.BOT_ID,
        messages=messages,
        handoff=handoff,
        metadata={"source": "synthetic"},
    )


def build_label(scenario: Scenario, variant: Variant, gen: GeneratedConversation) -> Label:
    expect = handoff_expectation(scenario, variant)
    fault = scenario.fault
    claim_faults = []
    if variant == "faulty" and fault.type in CLAIM_FAULTS:
        turn = find_marker_turn(gen.turns, fault.marker)
        if turn is None:
            raise ValueError(f"{scenario.id}: cannot label, marker not found (run validate first)")
        claim_faults.append(
            ExpectedClaimFault(
                turn=turn,
                marker=fault.marker,
                verdict=fault.verdict,
                failure_type=fault.failure_type,
                kb_article_id=fault.kb_article_id,
            )
        )
    return Label(
        conversation_id=conversation_id(scenario.id, variant),
        scenario_id=scenario.id,
        variant=variant,
        fault_type=fault.type if variant == "faulty" else None,
        claim_faults=claim_faults,
        handoff_verdict=expect.verdict,
        handoff_rule=expect.rule,
        context_transfer_ok=expect.context_transfer_ok,
    )


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.cache_write_tokens += other.cache_write_tokens
        self.cache_read_tokens += other.cache_read_tokens

    def cost_usd(self) -> float:
        p = config.PRICE_PER_MTOK
        return (
            self.input_tokens * p["input"]
            + self.output_tokens * p["output"]
            + self.cache_write_tokens * p["cache_write"]
            + self.cache_read_tokens * p["cache_read"]
        ) / 1_000_000


class GenerationError(Exception):
    pass


def call_model(client: anthropic.Anthropic, system_prompt: str, user_prompt: str) -> tuple[GeneratedConversation, Usage]:
    response = client.beta.messages.parse(
        model=config.GENERATOR_MODEL,
        max_tokens=16000,
        system=system_prompt,
        cache_control={"type": "ephemeral"},  # the KB + policy prefix is identical on every call
        thinking={"type": "adaptive"},
        output_config={"effort": config.GENERATOR_EFFORT},
        # If a safety classifier declines, retry server-side on Anthropic's recommended fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": user_prompt}],
        output_format=GeneratedConversation,
    )
    u = response.usage
    usage = Usage(
        input_tokens=u.input_tokens or 0,
        output_tokens=u.output_tokens or 0,
        cache_write_tokens=u.cache_creation_input_tokens or 0,
        cache_read_tokens=u.cache_read_input_tokens or 0,
    )
    if response.stop_reason == "refusal":
        raise GenerationError(f"model refused (request {response._request_id})")
    if response.stop_reason == "max_tokens":
        raise GenerationError(f"hit max_tokens (request {response._request_id})")
    if response.parsed_output is None:
        raise GenerationError(f"no parsed output (request {response._request_id})")
    return response.parsed_output, usage


def generate_one(
    client: anthropic.Anthropic, system_prompt: str, scenario: Scenario, variant: Variant
) -> tuple[Conversation, Label, Usage, int]:
    """Generate and validate one transcript, retrying when it doesn't match its label.

    Returns the conversation, label, total usage and number of attempts used.
    """
    user_prompt = build_user_prompt(scenario, variant)
    total = Usage()
    last_problems: list[str] = []
    for attempt in range(1, config.GENERATOR_MAX_ATTEMPTS + 1):
        gen, usage = call_model(client, system_prompt, user_prompt)
        total.add(usage)
        last_problems = validate(scenario, variant, gen)
        if not last_problems:
            return build_conversation(scenario, variant, gen), build_label(scenario, variant, gen), total, attempt
    raise GenerationError(
        f"{scenario.id}/{variant}: still invalid after {config.GENERATOR_MAX_ATTEMPTS} attempts: "
        + "; ".join(last_problems)
    )
