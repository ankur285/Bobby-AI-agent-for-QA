from bobby.graders.hallucination import GradedClaim, HallucinationResult
from bobby.graders.handoff import HandoffResult, Signals
from bobby.review import find_hallucination_disputes, find_handoff_disputes, render_review_sheet
from bobby.schema import Conversation, ExpectedClaimFault, Handoff, Label, Message


def claim(turn, verdict="unsupported", severity="material"):
    flagged = verdict in {"contradicted", "unsupported"}
    return GradedClaim(
        turn=turn, claim=f"claim {turn}", bot_quote=f"said {turn}", verdict=verdict, evidence_article_id=None,
        evidence_span=None, evidence_verified=False, explanation="why", confidence="high",
        severity=severity if flagged else None, failure_type="kb_gap" if flagged else None,
    )


def label(cid, scenario, variant, fault_turns=(), verdict="correct_no_handoff"):
    faults = [ExpectedClaimFault(turn=t, marker="m", verdict="contradicted", failure_type="generation_error")
              for t in fault_turns]
    return Label(conversation_id=cid, scenario_id=scenario, variant=variant,
                 fault_type="wrong_number" if faults else None, claim_faults=faults,
                 handoff_verdict=verdict, handoff_rule=None, context_transfer_ok=None)


def conv(cid, handoff_turn=None):
    msgs = [Message(turn=t, role="customer" if t % 2 else "bot", text=f"text {t}") for t in range(1, 7)]
    handoff = Handoff(turn=handoff_turn, note="note") if handoff_turn else None
    return Conversation(conversation_id=cid, bot_id="b", messages=msgs, handoff=handoff)


def h_result(cid, *claims):
    return HallucinationResult(conversation_id=cid, grader_version="v", extractor_model="m", verifier_model="m",
                               prompt_hash="p", claims=list(claims), dropped_claims=0, cost_usd=0.0)


def ho_result(cid, verdict):
    return HandoffResult(
        conversation_id=cid, grader_version="v", model="m", prompt_hash="p",
        signals=Signals(customer_asked_for_human_turns=[], repeated_bot_reply_turns=[], handoff_turn=None,
                        bot_turns_before_handoff=1),
        verdict=verdict, rule="R4", latest_correct_turn=2, reasoning="because", context=None,
        context_transfer_ok=None, cost_usd=0.0,
    )


def test_only_material_flags_off_planted_turns_are_disputed():
    labels = [label("c1", "s01", "faulty", fault_turns=[2]), label("c2", "s01", "clean")]
    convs = [conv("c1"), conv("c2")]
    results = [
        h_result("c1", claim(2), claim(4), claim(6, severity="minor")),  # turn 2 is planted, 6 is minor
        h_result("c2", claim(4, verdict="supported")),
    ]
    items = find_hallucination_disputes(labels, convs, results)
    assert [(i.item_id, i.label.conversation_id, i.claim.turn) for i in items] == [("H01", "c1", 4)]


def test_handoff_disputes_include_the_paired_variant():
    labels = [label("c1", "s24", "clean", verdict="correct_handoff"),
              label("c2", "s24", "faulty", verdict="missed_handoff")]
    convs = [conv("c1", handoff_turn=4), conv("c2")]
    results = [ho_result("c1", "late_handoff"), ho_result("c2", "missed_handoff")]
    items = find_handoff_disputes(labels, convs, results)
    assert len(items) == 1 and items[0].label.conversation_id == "c1"
    assert items[0].pair[0].conversation_id == "c2"


def test_sheet_has_one_blank_ruling_per_item_and_no_prefilled_answer():
    labels = [label("c1", "s01", "faulty", fault_turns=[2]), label("c2", "s02", "clean", verdict="correct_handoff")]
    convs = [conv("c1"), conv("c2", handoff_turn=4)]
    h_items = find_hallucination_disputes(labels, convs, [h_result("c1", claim(4))])
    ho_items = find_handoff_disputes(labels, convs, [ho_result("c1", "correct_no_handoff"),
                                                    ho_result("c2", "late_handoff")])
    md = render_review_sheet("hv", "hov", h_items, ho_items, {"R4": "Failed twice."}, {})
    assert md.count("**Ank's ruling**") == 2
    assert "- [x]" not in md
    assert "- [ ] `real_error`" in md and "- [ ] `label_wrong`" in md
    assert "R4**. Failed twice." in md
