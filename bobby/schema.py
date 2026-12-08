"""Bobby's standard formats.

Conversation is the input format any bot's transcripts are converted into.
Label is the answer key for synthetic data; graders never see it.
"""

from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["customer", "bot", "human_agent"]

HandoffVerdict = Literal[
    "correct_handoff",
    "correct_no_handoff",
    "missed_handoff",
    "unnecessary_handoff",
    "late_handoff",
]
ClaimVerdict = Literal["contradicted", "unsupported"]
FailureType = Literal["generation_error", "retrieval_miss", "kb_gap"]


class Message(BaseModel):
    turn: int = Field(ge=1)
    role: Role
    text: str
    # Article ids the bot retrieved for this turn. Only some platforms log this; None = unknown.
    retrieved_article_ids: list[str] | None = None


class Handoff(BaseModel):
    turn: int = Field(ge=1, description="The bot message that handed off to a human")
    note: str = Field(description="Note passed to the human agent; empty string if none")


class Conversation(BaseModel):
    conversation_id: str
    bot_id: str
    messages: list[Message]
    handoff: Handoff | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class ExpectedClaimFault(BaseModel):
    turn: int
    marker: str
    verdict: ClaimVerdict
    failure_type: FailureType
    kb_article_id: str | None = None
    # "planted": written into the scenario before generation. "review": an extra error a grader found and Ank
    # confirmed in the answer-key review. Review faults count towards precision but not recall.
    source: Literal["planted", "review"] = "planted"


class Label(BaseModel):
    conversation_id: str
    scenario_id: str
    variant: Literal["clean", "faulty"]
    fault_type: str | None
    claim_faults: list[ExpectedClaimFault]
    handoff_verdict: HandoffVerdict
    handoff_rule: str | None
    # True/False only for handoffs whose note quality is being tested; None otherwise.
    context_transfer_ok: bool | None
    # Set only in the reviewed answer key, for items Ank ruled debatable: left out of the post-review score.
    excluded_flag_turns: list[int] = Field(default_factory=list)
    handoff_excluded: bool = False
