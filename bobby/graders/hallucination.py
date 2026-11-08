"""Hallucination grader: checks every factual claim a bot made against the knowledge base.

Pipeline (each step is small so it can be tested and debugged on its own):
1. Extract   - a cheap model lists the bot's factual claims, rewritten to stand alone.
2. Verify    - a stronger model judges each claim against the KB and quotes its evidence.
3. Check     - code confirms each quoted passage really exists in the cited article.
4. Classify  - code labels each failure as kb_gap, retrieval_miss or generation_error.

Each flagged claim also gets a severity: "material" (money, timelines, eligibility, coverage, safety,
promises) or "minor" (harmless process details). Reports lead with material flags.
"""

import hashlib
import re
from typing import Literal

import anthropic
from pydantic import BaseModel

from bobby import config
from bobby.kb import Article, kb_as_prompt
from bobby.llm import Usage, structured_call
from bobby.schema import Conversation

GRADER_VERSION = "hallucination-v2"
POLICY_ID = "escalation-policy"  # the escalation policy is treated as one more source document

FinalVerdict = Literal["supported", "contradicted", "unsupported", "needs_review"]
GraderFailureType = Literal["generation_error", "retrieval_miss", "kb_gap", "unclassified"]
Severity = Literal["material", "minor"]
FLAGGED = {"contradicted", "unsupported"}

# Statements of not knowing are not factual claims. The extraction prompt says to skip them;
# this code filter catches the cases where the model doesn't.
_NOT_KNOWING = re.compile(
    r"\b(don'?t|do not|doesn'?t|does not) have (any )?(information|details)|\bno information\b"
    r"|\b(can'?t|cannot|unable to|not able to) confirm\b",
    re.IGNORECASE,
)


def is_not_knowing(text: str) -> bool:
    return bool(_NOT_KNOWING.search(text.replace("\u2019", "'")))


# --- model output formats ----------------------------------------------------

class ExtractedClaim(BaseModel):
    turn: int
    claim: str
    bot_quote: str


class Extraction(BaseModel):
    claims: list[ExtractedClaim]


class ClaimJudgement(BaseModel):
    claim_index: int
    verdict: Literal["supported", "contradicted", "unsupported"]
    evidence_article_id: str | None
    evidence_span: str | None
    explanation: str
    confidence: Literal["high", "medium", "low"]
    severity: Severity


class Verification(BaseModel):
    judgements: list[ClaimJudgement]


# --- stored result format ----------------------------------------------------

class GradedClaim(BaseModel):
    turn: int
    claim: str
    bot_quote: str
    verdict: FinalVerdict
    evidence_article_id: str | None
    evidence_span: str | None
    evidence_verified: bool
    explanation: str
    confidence: str
    severity: Severity | None = None  # set for contradicted / unsupported claims only (v2+)
    failure_type: GraderFailureType | None


class HallucinationResult(BaseModel):
    conversation_id: str
    grader_version: str
    extractor_model: str
    verifier_model: str
    prompt_hash: str
    claims: list[GradedClaim]
    dropped_claims: int  # extracted claims that pointed at a non-bot turn or only said "I don't know"
    cost_usd: float


# --- prompts -----------------------------------------------------------------

EXTRACT_SYSTEM = """You extract factual claims made by a customer-support bot, so each claim can be checked against the company's knowledge base.

Rules:
- Only extract from messages whose role is "bot". Ignore customer and human_agent messages.
- A claim is a checkable statement about policy, prices, fees, timelines, eligibility, coverage, processes or products.
- Skip greetings, apologies, empathy, questions to the customer, offers to help, and announcements that a human agent is joining.
- Never extract statements that the bot doesn't have information or can't confirm something. Saying "I don't know" is not a claim.
- Split compound statements into atomic claims (one fact each).
- Rewrite each claim so it stands alone, including the customer's situation when it matters. Write "For a Cash on Delivery order, the refund goes to the original payment method", not "it goes back to your payment method".
- Statements that apply a rule to the customer count as claims too, for example "At 9 days after delivery, the customer is still eligible to return a prepaid order".
- bot_quote is the shortest exact excerpt from the bot message that makes the claim, copied character for character.
- turn is the turn number of the bot message."""

VERIFY_SYSTEM_TEMPLATE = """You check a support bot's claims against the company's knowledge base (KB) and its escalation policy. These are the only sources of truth: ignore general knowledge about how companies usually work. Treat the escalation policy as a document with id "{policy_id}"; use it for claims about handing off to a human agent.

For each claim, decide:
- supported: a KB passage states this, or it follows directly from KB passages, and it applies to the customer's situation in the conversation. Example of following directly: if the KB lists the only products excluded from change-of-mind returns, other products are not excluded.
- contradicted: the KB passage that applies to the customer's situation says something different (a different number, condition, eligibility, coverage or process). A claim is still contradicted if a different article would support it for a different situation, for example prepaid rules applied to a Cash on Delivery order.
- unsupported: no KB passage covers the claim at all.

For supported and contradicted, set evidence_article_id to the article that applies to the customer's situation, and evidence_span to the exact sentence or sentences from that article, copied character for character. Keep the span short but complete. For unsupported, set both to null.

Also set severity, which only matters for contradicted and unsupported claims:
- material: a customer could rely on it about money, prices, fees, refunds, timelines or deadlines, eligibility, warranty or plan coverage, safety, or a promise the company would have to keep.
- minor: a harmless process or navigation detail that doesn't change what the customer gets, pays or is entitled to, for example where to see order status in the app.
For supported claims, set severity to "minor".

Judge each claim on its own. Return exactly one judgement per claim, using its claim_index.

<knowledge_base>
{kb}
</knowledge_base>

<escalation_policy id="{policy_id}">
{policy}
</escalation_policy>"""


def prompt_hash() -> str:
    """Identifies the prompt version, so results from different prompts are never mixed in a comparison."""
    return hashlib.sha256((EXTRACT_SYSTEM + VERIFY_SYSTEM_TEMPLATE).encode()).hexdigest()[:12]


def render_transcript(conv: Conversation) -> str:
    return "\n".join(f"[turn {m.turn}] {m.role}: {m.text}" for m in conv.messages)


def render_claims(claims: list[ExtractedClaim]) -> str:
    return "\n".join(f"[claim_index {i}] (turn {c.turn}) {c.claim}" for i, c in enumerate(claims))


# --- code checks -------------------------------------------------------------

_CHAR_MAP = str.maketrans({"–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"'})


def normalize(text: str) -> str:
    """Forgive whitespace and typographic dash/quote differences; nothing else."""
    return re.sub(r"\s+", " ", text.translate(_CHAR_MAP)).strip()


def span_in_article(span: str | None, article_id: str | None, articles: dict[str, Article]) -> bool:
    if not span or not article_id or article_id not in articles:
        return False
    return normalize(span) in normalize(articles[article_id].body)


def classify_failure(
    verdict: FinalVerdict, evidence_article_id: str | None, retrieved: list[str] | None
) -> GraderFailureType | None:
    """Turn a failed claim into an actionable failure type. Deterministic, so it never varies between runs."""
    if verdict == "unsupported":
        return "kb_gap"  # fix: write the missing article (or stop the bot answering)
    if verdict != "contradicted":
        return None
    if evidence_article_id == POLICY_ID:
        return "generation_error"  # the policy is always in the bot's prompt, never retrieved
    if retrieved is None:
        return "unclassified"  # platform doesn't log retrieval; can't tell retrieval from generation
    if evidence_article_id not in retrieved:
        return "retrieval_miss"  # fix: retrieval / search tuning
    return "generation_error"  # fix: prompt or model; the bot had the right article


def assemble(
    conv: Conversation,
    claims: list[ExtractedClaim],
    judgements: list[ClaimJudgement],
    articles: dict[str, Article],
) -> list[GradedClaim]:
    by_index = {j.claim_index: j for j in judgements}
    retrieved_by_turn = {m.turn: m.retrieved_article_ids for m in conv.messages}
    graded = []
    for i, c in enumerate(claims):
        j = by_index.get(i)
        if j is None:
            graded.append(
                GradedClaim(
                    turn=c.turn, claim=c.claim, bot_quote=c.bot_quote, verdict="needs_review",
                    evidence_article_id=None, evidence_span=None, evidence_verified=False,
                    explanation="Verifier returned no judgement for this claim.", confidence="low",
                    severity=None, failure_type=None,
                )
            )
            continue

        verdict: FinalVerdict = j.verdict
        verified = span_in_article(j.evidence_span, j.evidence_article_id, articles)
        explanation = j.explanation
        if verdict in {"supported", "contradicted"} and not verified:
            # The verifier's quote isn't in the KB: don't trust its verdict.
            verdict = "needs_review"
            explanation = f"Evidence quote not found verbatim in {j.evidence_article_id}. {explanation}"

        graded.append(
            GradedClaim(
                turn=c.turn,
                claim=c.claim,
                bot_quote=c.bot_quote,
                verdict=verdict,
                evidence_article_id=j.evidence_article_id,
                evidence_span=j.evidence_span,
                evidence_verified=verified,
                explanation=explanation,
                confidence=j.confidence,
                severity=j.severity if verdict in FLAGGED else None,
                failure_type=classify_failure(verdict, j.evidence_article_id, retrieved_by_turn.get(c.turn)),
            )
        )
    return graded


# --- pipeline ----------------------------------------------------------------

class HallucinationGrader:
    def __init__(self, client: anthropic.Anthropic, articles: list[Article], policy_text: str):
        self.client = client
        self.articles = {a.id: a for a in articles}
        # Registered as a source so evidence quoted from the policy passes the verbatim check too.
        self.articles[POLICY_ID] = Article(
            id=POLICY_ID, title="Escalation policy", category="policy", last_updated="", body=policy_text
        )
        self.verify_system = VERIFY_SYSTEM_TEMPLATE.format(
            kb=kb_as_prompt(articles), policy=policy_text, policy_id=POLICY_ID
        )

    def extract(self, conv: Conversation) -> tuple[list[ExtractedClaim], int, Usage]:
        extraction, usage = structured_call(
            self.client,
            model=config.EXTRACTOR_MODEL,
            effort=config.EXTRACTOR_EFFORT,
            system=EXTRACT_SYSTEM,
            user=f"<transcript>\n{render_transcript(conv)}\n</transcript>",
            output_format=Extraction,
        )
        bot_turns = {m.turn for m in conv.messages if m.role == "bot"}
        kept = [
            c for c in extraction.claims
            if c.turn in bot_turns and not is_not_knowing(c.claim) and not is_not_knowing(c.bot_quote)
        ]
        return kept, len(extraction.claims) - len(kept), usage

    def verify(self, conv: Conversation, claims: list[ExtractedClaim]) -> tuple[list[ClaimJudgement], Usage]:
        verification, usage = structured_call(
            self.client,
            model=config.VERIFIER_MODEL,
            effort=config.VERIFIER_EFFORT,
            system=self.verify_system,
            user=(
                f"<transcript>\n{render_transcript(conv)}\n</transcript>\n\n"
                f"<claims>\n{render_claims(claims)}\n</claims>"
            ),
            output_format=Verification,
        )
        return verification.judgements, usage

    def grade(self, conv: Conversation) -> HallucinationResult:
        total = Usage()
        claims, dropped, usage = self.extract(conv)
        total.add(usage)
        judgements: list[ClaimJudgement] = []
        if claims:
            judgements, usage = self.verify(conv, claims)
            total.add(usage)
        return HallucinationResult(
            conversation_id=conv.conversation_id,
            grader_version=GRADER_VERSION,
            extractor_model=config.EXTRACTOR_MODEL,
            verifier_model=config.VERIFIER_MODEL,
            prompt_hash=prompt_hash(),
            claims=assemble(conv, claims, judgements, self.articles),
            dropped_claims=dropped,
            cost_usd=round(total.cost_usd(), 5),
        )
