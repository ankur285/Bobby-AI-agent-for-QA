import pytest

from bobby.evaluation import evaluate_hallucination, evaluate_handoff
from bobby.graders.hallucination import GradedClaim, HallucinationResult
from bobby.graders.handoff import HandoffResult, Signals
from bobby.review import (
    apply_rulings, find_hallucination_disputes, find_handoff_disputes, parse_rulings, render_review_sheet,
)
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


# --- applying the rulings -------------------------------------------------------------------------------------

def _sheet_with_rulings(h_items, ho_items, choices: dict[str, str], notes: dict[str, str] | None = None) -> str:
    """Render a sheet and tick boxes the way Ank does: choices maps item id -> ruling key."""
    md = render_review_sheet("hv", "hov", h_items, ho_items, {}, {})
    sections = md.split("\n### ")
    for i, section in enumerate(sections):
        item_id = section.split(".", 1)[0]
        if item_id in choices:
            section = section.replace(f"- [ ] `{choices[item_id]}`", f"- [x] `{choices[item_id]}`")
        if notes and item_id in notes:
            section = section.replace("**Ank's notes:** ", f"**Ank's notes:** {notes[item_id]}")
        sections[i] = section
    return "\n### ".join(sections)


def _fixture():
    labels = [label("c1", "s01", "faulty", fault_turns=[2]),
              label("c2", "s02", "clean", verdict="correct_handoff"),
              label("c3", "s03", "clean", verdict="correct_handoff")]
    convs = [conv("c1"), conv("c2", handoff_turn=4), conv("c3", handoff_turn=4)]
    h_results = [h_result("c1", claim(2), claim(4), claim(6)), h_result("c2", claim(2)), h_result("c3")]
    ho_results = [ho_result("c1", "correct_no_handoff"), ho_result("c2", "late_handoff"),
                  ho_result("c3", "late_handoff")]
    h_items = find_hallucination_disputes(labels, convs, h_results)  # H01 c1/4, H02 c1/6, H03 c2/2
    ho_items = find_handoff_disputes(labels, convs, ho_results)  # HO1 c2, HO2 c3
    return labels, h_results, ho_results, h_items, ho_items


def test_rulings_round_trip_from_sheet_to_reviewed_labels():
    labels, h_results, ho_results, h_items, ho_items = _fixture()
    sheet = _sheet_with_rulings(
        h_items, ho_items,
        {"H01": "real_error", "H02": "debatable", "H03": "grader_error", "HO1": "label_wrong", "HO2": "debatable"},
        notes={"H01": "failure_type: generation_error, the bot had the article"})
    rulings = parse_rulings(sheet)
    assert [(r.item_id, r.conversation_id, r.turn, r.ruling) for r in rulings] == [
        ("H01", "c1", 4, "real_error"), ("H02", "c1", 6, "debatable"), ("H03", "c2", 2, "grader_error"),
        ("HO1", "c2", None, "label_wrong"), ("HO2", "c3", None, "debatable")]

    reviewed = {l.conversation_id: l for l in apply_rulings(labels, h_results, ho_results, rulings)}
    added = [f for f in reviewed["c1"].claim_faults if f.source == "review"]
    assert [(f.turn, f.failure_type, f.marker) for f in added] == [(4, "generation_error", "said 4")]
    assert reviewed["c1"].excluded_flag_turns == [6]
    assert reviewed["c2"].claim_faults == [] and reviewed["c2"].handoff_verdict == "late_handoff"
    assert reviewed["c3"].handoff_excluded and reviewed["c3"].handoff_verdict == "correct_handoff"
    # The original answer key is untouched.
    assert len(labels[0].claim_faults) == 1 and labels[1].handoff_verdict == "correct_handoff"


def test_review_faults_raise_precision_but_not_recall():
    labels, h_results, ho_results, h_items, ho_items = _fixture()
    sheet = _sheet_with_rulings(
        h_items, ho_items,
        {"H01": "real_error", "H02": "debatable", "H03": "grader_error", "HO1": "label_wrong", "HO2": "debatable"})
    reviewed = apply_rulings(labels, h_results, ho_results, parse_rulings(sheet))

    strict = evaluate_hallucination(labels, h_results)
    post = evaluate_hallucination(reviewed, h_results)
    assert (strict.flags_on_planted_turns, strict.flags_total) == (1, 4)
    assert (post.flags_on_planted_turns, post.flags_total) == (2, 3)  # H01 now correct, H02 excluded
    assert (post.flags_on_review_faults, post.flags_excluded) == (1, 1)
    assert (post.caught, post.planted) == (strict.caught, strict.planted) == (1, 1)
    assert post.clean_convs_flagged == strict.clean_convs_flagged == 1  # c2's grader_error flag stays false

    ho_post = evaluate_handoff(reviewed, ho_results)
    assert (ho_post.correct, ho_post.total, ho_post.excluded) == (2, 2, 1)


def test_a_flag_on_a_confirmed_error_in_a_clean_conversation_is_not_a_false_flag():
    labels, h_results, ho_results, h_items, ho_items = _fixture()
    sheet = _sheet_with_rulings(
        h_items, ho_items,
        {"H01": "grader_error", "H02": "grader_error", "H03": "real_error", "HO1": "grader_wrong",
         "HO2": "grader_wrong"})
    reviewed = apply_rulings(labels, h_results, ho_results, parse_rulings(sheet))
    assert evaluate_hallucination(reviewed, h_results).clean_convs_flagged == 0


def test_sheet_with_a_missing_or_double_tick_is_rejected():
    _, _, _, h_items, ho_items = _fixture()
    missing = _sheet_with_rulings(h_items, ho_items, {"H01": "real_error", "H03": "debatable",
                                                      "HO1": "label_wrong", "HO2": "debatable"})  # H02 left blank
    with pytest.raises(ValueError, match="H02: 0 boxes ticked"):
        parse_rulings(missing)
    double = _sheet_with_rulings(h_items, ho_items, {"H01": "real_error", "H02": "debatable", "H03": "debatable",
                                                     "HO1": "label_wrong", "HO2": "debatable"})
    double = double.replace("- [ ] `grader_error`", "- [x] `grader_error`", 1)  # second tick on H01
    with pytest.raises(ValueError, match="H01: 2 boxes ticked"):
        parse_rulings(double)


def test_ruling_for_a_flag_the_results_no_longer_have_is_rejected():
    labels, h_results, ho_results, h_items, ho_items = _fixture()
    sheet = _sheet_with_rulings(h_items, ho_items, {"H01": "real_error", "H02": "debatable", "H03": "grader_error",
                                                    "HO1": "label_wrong", "HO2": "debatable"})
    regraded = [h_result("c1", claim(2)), h_results[1], h_results[2]]  # turn 4 and 6 flags gone
    with pytest.raises(ValueError, match="no material flag on c1 turn 4"):
        apply_rulings(labels, regraded, ho_results, parse_rulings(sheet))
