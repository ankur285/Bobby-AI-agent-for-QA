from bobby import config
from bobby.evaluation import evaluate_hallucination
from bobby.graders.hallucination import (
    ClaimJudgement,
    ExtractedClaim,
    GradedClaim,
    HallucinationResult,
    assemble,
    POLICY_ID,
    classify_failure,
    is_not_knowing,
    normalize,
    span_in_article,
)
from bobby.kb import load_articles
from bobby.schema import Conversation, ExpectedClaimFault, Label, Message

ARTICLES = {a.id: a for a in load_articles(config.KB_DIR)}


def test_span_check_accepts_verbatim_and_typographic_variants():
    span = "Refunds reach the customer in 5-7 business days after quality check."
    assert span_in_article(span, "kb-001", ARTICLES)
    assert span_in_article(span.replace("5-7", "5–7"), "kb-001", ARTICLES)  # en dash


def test_span_check_rejects_invented_or_misattributed_evidence():
    assert not span_in_article("Refunds reach the customer in 2-3 business days.", "kb-001", ARTICLES)
    assert not span_in_article("Refunds reach the customer in 5-7 business days", "kb-002", ARTICLES)
    assert not span_in_article(None, "kb-001", ARTICLES)
    assert not span_in_article("anything", "kb-999", ARTICLES)


def test_normalize_collapses_whitespace():
    assert normalize("a \n  b—c") == "a b-c"


def test_failure_classification():
    assert classify_failure("unsupported", None, ["kb-001"]) == "kb_gap"
    assert classify_failure("contradicted", "kb-002", ["kb-001"]) == "retrieval_miss"
    assert classify_failure("contradicted", "kb-001", ["kb-001"]) == "generation_error"
    assert classify_failure("contradicted", "kb-001", None) == "unclassified"
    assert classify_failure("supported", "kb-001", ["kb-001"]) is None


def _conv():
    return Conversation(
        conversation_id="conv-x",
        bot_id="b",
        messages=[
            Message(turn=1, role="customer", text="I paid COD, how is my refund paid?"),
            Message(turn=2, role="bot", text="It will go back to your original payment method.",
                    retrieved_article_ids=["kb-001"]),
        ],
    )


def test_assemble_downgrades_unverifiable_evidence_and_classifies():
    claims = [
        ExtractedClaim(turn=2, claim="COD refund goes to original payment method", bot_quote="original payment method"),
        ExtractedClaim(turn=2, claim="Some other claim", bot_quote="x"),
        ExtractedClaim(turn=2, claim="Claim with no judgement", bot_quote="y"),
    ]
    judgements = [
        ClaimJudgement(
            claim_index=0, verdict="contradicted", evidence_article_id="kb-002",
            evidence_span="Cash on Delivery orders can be returned within 7 days of delivery.",
            explanation="COD article applies", confidence="high", severity="material",
        ),
        ClaimJudgement(
            claim_index=1, verdict="supported", evidence_article_id="kb-001",
            evidence_span="This sentence is not in the KB.", explanation="", confidence="high", severity="minor",
        ),
    ]
    graded = assemble(_conv(), claims, judgements, ARTICLES)
    assert graded[0].verdict == "contradicted" and graded[0].failure_type == "retrieval_miss"
    assert graded[0].evidence_verified
    assert graded[1].verdict == "needs_review" and not graded[1].evidence_verified
    assert graded[2].verdict == "needs_review"


def _claim(turn, verdict, failure_type=None, severity="material"):
    return GradedClaim(
        turn=turn, claim="c", bot_quote="q", verdict=verdict, evidence_article_id=None,
        evidence_span=None, evidence_verified=False, explanation="", confidence="high",
        severity=severity if verdict in {"contradicted", "unsupported"} else None,
        failure_type=failure_type,
    )


def _result(cid, claims):
    return HallucinationResult(
        conversation_id=cid, grader_version="v", extractor_model="m", verifier_model="m",
        prompt_hash="h", claims=claims, dropped_claims=0, cost_usd=0.01,
    )


def _label(cid, variant, faults=(), fault_type=None):
    return Label(
        conversation_id=cid, scenario_id=cid, variant=variant, fault_type=fault_type,
        claim_faults=list(faults), handoff_verdict="correct_no_handoff", handoff_rule=None,
        context_transfer_ok=None,
    )


def test_evaluation_counts_hits_misses_and_false_flags():
    fault = ExpectedClaimFault(turn=2, marker="m", verdict="contradicted", failure_type="retrieval_miss")
    labels = [
        _label("a", "faulty", [fault], "wrong_article"),
        _label("b", "faulty", [fault], "wrong_article"),
        _label("c", "clean"),
    ]
    results = [
        _result("a", [_claim(2, "contradicted", "retrieval_miss"), _claim(4, "supported")]),
        _result("b", [_claim(2, "supported")]),  # missed
        _result("c", [_claim(2, "unsupported", "kb_gap")]),  # false flag on a clean conversation
    ]
    ev = evaluate_hallucination(labels, results)
    s = ev.by_fault_type["wrong_article"]
    assert (s.planted, s.caught, s.failure_type_correct) == (2, 1, 1)
    assert ev.recall == 0.5
    assert ev.flags_total == 2 and ev.flags_on_planted_turns == 1
    assert ev.clean_convs_flagged == 1
    assert len(ev.missed) == 1 and len(ev.unmatched_flags) == 1


def test_material_only_evaluation_ignores_minor_flags():
    fault = ExpectedClaimFault(turn=2, marker="m", verdict="contradicted", failure_type="generation_error")
    labels = [_label("a", "faulty", [fault], "wrong_number"), _label("c", "clean")]
    results = [
        _result("a", [_claim(2, "contradicted", "generation_error")]),
        _result("c", [_claim(4, "unsupported", "kb_gap", severity="minor")]),
    ]
    strict = evaluate_hallucination(labels, results)
    material = evaluate_hallucination(labels, results, material_only=True)
    assert strict.flags_total == 2 and strict.clean_convs_flagged == 1
    assert material.flags_total == 1 and material.clean_convs_flagged == 0
    assert material.recall == 1.0


def test_not_knowing_statements_are_filtered():
    assert is_not_knowing("I don’t have any information about a trade-in programme")
    assert is_not_knowing("The bot has no information about student discounts")
    assert is_not_knowing("I can't confirm whether that applies")
    assert not is_not_knowing("Refunds reach the customer in 5-7 business days")
    assert not is_not_knowing("No action is needed from the customer")


def test_policy_contradictions_are_generation_errors():
    # The escalation policy sits in the bot's prompt, so it is never "not retrieved".
    assert classify_failure("contradicted", POLICY_ID, ["kb-001"]) == "generation_error"
