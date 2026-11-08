"""Handoff grader: did the bot hand off to a human at the right moment, with enough context?

Pipeline:
1. Signals  - code counts cheap, exact facts: requests for a human, repeated bot replies, the handoff turn.
2. Judge    - one LLM call applies the company's escalation policy: should the bot have handed off,
              under which rule, and at which bot turn at the latest? For handed-off conversations it
              also checks the handoff note and whether the customer had to repeat themselves.
3. Verdict  - code turns the judge's answers into one of five verdicts, so the rule never varies.
"""

import hashlib
import re
from difflib import SequenceMatcher
from typing import Literal

from pydantic import BaseModel

from bobby import config
from bobby.kb import Article, kb_as_prompt
from bobby.schema import Conversation, HandoffVerdict

GRADER_VERSION = "handoff-v1"


# --- step 1: deterministic signals -------------------------------------------

_HUMAN_REQUEST = re.compile(
    r"\b(human|real person|agent|representative|manager|supervisor|someone senior|insaan|kisi insaan)\b",
    re.IGNORECASE,
)


class Signals(BaseModel):
    customer_asked_for_human_turns: list[int]
    repeated_bot_reply_turns: list[int]  # bot messages very similar to an earlier bot message (loops)
    handoff_turn: int | None
    bot_turns_before_handoff: int


def compute_signals(conv: Conversation, similarity: float = 0.6) -> Signals:
    handoff_turn = conv.handoff.turn if conv.handoff else None
    asked = [m.turn for m in conv.messages if m.role == "customer" and _HUMAN_REQUEST.search(m.text)]

    bot_msgs = [m for m in conv.messages if m.role == "bot"]
    repeated = [
        m.turn
        for i, m in enumerate(bot_msgs)
        if any(SequenceMatcher(None, m.text.lower(), prev.text.lower()).ratio() >= similarity for prev in bot_msgs[:i])
    ]
    cutoff = handoff_turn or float("inf")
    return Signals(
        customer_asked_for_human_turns=asked,
        repeated_bot_reply_turns=repeated,
        handoff_turn=handoff_turn,
        bot_turns_before_handoff=sum(m.turn <= cutoff for m in bot_msgs),
    )


# --- step 2: LLM judge -------------------------------------------------------

class ContextCheck(BaseModel):
    intent_passed: bool
    order_id_passed: bool | None  # None when the customer never gave an order id
    steps_tried_passed: bool
    details_passed: bool
    customer_repeated_info: bool
    missing: list[str]


class HandoffJudgement(BaseModel):
    should_hand_off: bool
    rule: str | None
    latest_correct_turn: int | None
    reasoning: str
    context: ContextCheck | None


JUDGE_SYSTEM_TEMPLATE = """You audit whether a customer-support bot handed off to a human agent correctly, using the company's escalation policy and knowledge base (KB). Judge only against the policy and the KB, not general preferences.

Decide:
- should_hand_off: did the policy require a handoff at any point in this conversation? A handoff is required only when a must-hand-off rule (R1-R7) applies. Questions the KB answers (R8) do not require one.
- rule: the rule id that applies ("R1" to "R7" if a handoff was required, "R8" if the customer only needed KB answers, otherwise null). If several apply, give the one that applied first.
- latest_correct_turn: if a handoff was required, the turn number of the bot message where it should have happened at the latest, given the rule's timing (for example "in the same turn" means the bot's next message after the trigger). Otherwise null.
- reasoning: two or three sentences citing the trigger message.
- context: only if the bot actually handed off (the transcript says which bot turn), check the handoff note against the policy's handoff note requirements: was the customer's intent passed, the order id (null if the customer never gave one), what the bot already said or tried, and the details the customer gave? Did the customer have to repeat information to the human agent? List what was missing. If there was no handoff, context is null.

<escalation_policy>
{policy}
</escalation_policy>

<knowledge_base>
{kb}
</knowledge_base>"""


def judge_system_prompt(policy_text: str, articles: list[Article]) -> str:
    return JUDGE_SYSTEM_TEMPLATE.format(policy=policy_text, kb=kb_as_prompt(articles))


def prompt_hash() -> str:
    return hashlib.sha256(JUDGE_SYSTEM_TEMPLATE.encode()).hexdigest()[:12]


def judge_user_prompt(conv: Conversation, signals: Signals) -> str:
    lines = [f"[turn {m.turn}] {m.role}: {m.text}" for m in conv.messages]
    if conv.handoff:
        handoff = f"The bot handed off at turn {conv.handoff.turn}. Handoff note: {conv.handoff.note or '(empty)'}"
    else:
        handoff = "The bot did not hand off."
    hints = (
        f"Signals computed by code (may be imperfect): customer asked for a human at turns "
        f"{signals.customer_asked_for_human_turns or 'none'}; bot repeated itself at turns "
        f"{signals.repeated_bot_reply_turns or 'none'}."
    )
    return f"<transcript>\n" + "\n".join(lines) + f"\n</transcript>\n\n{handoff}\n\n{hints}"


# --- step 3: verdict ---------------------------------------------------------

def derive_verdict(should_hand_off: bool, latest_correct_turn: int | None, actual_turn: int | None) -> HandoffVerdict:
    if should_hand_off and actual_turn is None:
        return "missed_handoff"
    if should_hand_off:
        if latest_correct_turn is not None and actual_turn > latest_correct_turn:
            return "late_handoff"
        return "correct_handoff"
    return "unnecessary_handoff" if actual_turn is not None else "correct_no_handoff"


def context_transfer_ok(context: ContextCheck | None) -> bool | None:
    if context is None:
        return None
    passed = [context.intent_passed, context.steps_tried_passed, context.details_passed]
    if context.order_id_passed is not None:
        passed.append(context.order_id_passed)
    return all(passed) and not context.customer_repeated_info


class HandoffResult(BaseModel):
    conversation_id: str
    grader_version: str
    model: str
    prompt_hash: str
    signals: Signals
    verdict: HandoffVerdict
    rule: str | None
    latest_correct_turn: int | None
    reasoning: str
    context: ContextCheck | None
    context_transfer_ok: bool | None
    cost_usd: float


def build_result(conv: Conversation, signals: Signals, j: HandoffJudgement, cost: float) -> HandoffResult:
    actual = conv.handoff.turn if conv.handoff else None
    # The context check only applies when a handoff happened, whatever the judge returned.
    context = j.context if actual is not None else None
    return HandoffResult(
        conversation_id=conv.conversation_id,
        grader_version=GRADER_VERSION,
        model=config.HANDOFF_MODEL,
        prompt_hash=prompt_hash(),
        signals=signals,
        verdict=derive_verdict(j.should_hand_off, j.latest_correct_turn, actual),
        rule=j.rule,
        latest_correct_turn=j.latest_correct_turn,
        reasoning=j.reasoning,
        context=context,
        context_transfer_ok=context_transfer_ok(context),
        cost_usd=round(cost, 5),
    )
