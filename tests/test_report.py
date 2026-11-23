from bobby.graders.hallucination import GradedClaim, HallucinationResult
from bobby.graders.handoff import ContextCheck, HandoffResult, Signals
from bobby.kb import Article
from bobby.report import UNCATEGORISED, build_report, parse_policy_rules, render_markdown
from bobby.schema import Conversation, Message

ARTICLES = [
    Article(id="kb-001", title="Returns for prepaid orders", category="returns", last_updated="2026-01-01", body="x"),
    Article(id="kb-002", title="Returns for COD orders", category="returns", last_updated="2026-01-01", body="x"),
]
RULES = {"R1": "The customer explicitly asks for a human agent.", "R8": "General policy questions."}


def claim(turn, verdict="contradicted", failure_type="generation_error", article="kb-001", severity="material"):
    flagged = verdict in {"contradicted", "unsupported"}
    return GradedClaim(
        turn=turn, claim=f"claim {turn}", bot_quote=f"bot said {turn}", verdict=verdict,
        evidence_article_id=article, evidence_span="passage" if article else None,
        evidence_verified=bool(article), explanation="why", confidence="high",
        severity=severity if flagged else None, failure_type=failure_type if flagged else None,
    )


def h_result(cid, *claims):
    return HallucinationResult(conversation_id=cid, grader_version="hallucination-vT", extractor_model="m",
                               verifier_model="m", prompt_hash="p", claims=list(claims), dropped_claims=0,
                               cost_usd=0.0)


def ho_result(cid, verdict, rule, handoff_turn=None, context=None, context_ok=None):
    return HandoffResult(
        conversation_id=cid, grader_version="handoff-vT", model="m", prompt_hash="p",
        signals=Signals(customer_asked_for_human_turns=[], repeated_bot_reply_turns=[],
                        handoff_turn=handoff_turn, bot_turns_before_handoff=1),
        verdict=verdict, rule=rule, latest_correct_turn=None, reasoning="because",
        context=context, context_transfer_ok=context_ok, cost_usd=0.0,
    )


def conv(cid, retrieved=None):
    return Conversation(conversation_id=cid, bot_id="b", messages=[
        Message(turn=1, role="customer", text="hi"),
        Message(turn=2, role="bot", text="bot reply", retrieved_article_ids=retrieved),
    ])


def build(h=(), ho=(), convs=()):
    return build_report(list(h), list(ho), list(convs), ARTICLES, RULES)


def test_routes_each_failure_type_to_its_owner_and_groups_by_article():
    r = build(h=[
        h_result("c1", claim(2, article="kb-001"), claim(4, article="kb-001")),
        h_result("c2", claim(2, failure_type="retrieval_miss", article="kb-002")),
    ])
    owners = {(g.issue_type, g.topic_id): g.owner for g in r.groups}
    assert owners == {("generation_error", "kb-001"): "Bot builder: prompt / model",
                      ("retrieval_miss", "kb-002"): "Bot builder: retrieval"}
    gen = next(g for g in r.groups if g.issue_type == "generation_error")
    assert gen.occurrences == 2 and gen.conversation_ids == {"c1"}
    assert gen.topic_title == "Returns for prepaid orders"


def test_missed_handoff_outranks_hallucinations_and_more_conversations_rank_higher():
    r = build(
        h=[h_result("c1", claim(2, article="kb-001")),
           h_result("c2", claim(2, article="kb-002")), h_result("c3", claim(2, article="kb-002"))],
        ho=[ho_result("c4", "missed_handoff", "R1")],
    )
    assert [(g.issue_type, g.topic_id) for g in r.groups] == [
        ("missed_handoff", "R1"), ("generation_error", "kb-002"), ("generation_error", "kb-001")]
    assert r.groups[0].topic_title.startswith("R1: The customer explicitly asks")


def test_kb_gap_uses_retrieved_article_or_falls_back_to_uncategorised():
    r = build(
        h=[h_result("c1", claim(2, verdict="unsupported", failure_type="kb_gap", article=None)),
           h_result("c2", claim(2, verdict="unsupported", failure_type="kb_gap", article=None))],
        convs=[conv("c1", retrieved=["kb-002"]), conv("c2", retrieved=[])],
    )
    assert {g.topic_id for g in r.groups} == {"kb-002", UNCATEGORISED}
    assert all(g.owner == "Content / KB team" for g in r.groups)


def test_uncategorised_kb_gaps_keep_one_example_per_conversation():
    gaps = [h_result(f"c{i}", claim(2, verdict="unsupported", failure_type="kb_gap", article=None),
                     claim(4, verdict="unsupported", failure_type="kb_gap", article=None)) for i in range(4)]
    r = build(h=gaps)
    (g,) = r.groups
    assert g.occurrences == 8 and [e.conversation_id for e in g.examples] == ["c0", "c1", "c2", "c3"]


def test_minor_flags_go_to_appendix_and_dont_count_as_issues():
    r = build(h=[h_result("c1", claim(2, verdict="unsupported", failure_type="kb_gap", article=None,
                                      severity="minor"))])
    assert r.groups == [] and len(r.minor_groups) == 1
    assert r.conversations_with_issues == 0


def test_clean_results_give_an_empty_report_that_still_renders():
    r = build(h=[h_result("c1", claim(2, verdict="supported"))], ho=[ho_result("c1", "correct_no_handoff", "R8")])
    assert r.groups == [] and r.conversations_graded == 1
    assert "No material issues found" in render_markdown(r)


def test_bad_handoff_note_is_its_own_issue_with_missing_items_as_evidence():
    ctx = ContextCheck(intent_passed=True, order_id_passed=False, steps_tried_passed=True, details_passed=True,
                       customer_repeated_info=True, missing=["order id"])
    r = build(ho=[ho_result("c1", "correct_handoff", "R1", handoff_turn=2, context=ctx, context_ok=False)],
              convs=[conv("c1")])
    (g,) = r.groups
    assert g.issue_type == "handoff_context" and g.owner == "Bot builder: handoff integration"
    assert g.examples[0].evidence == "Missing: order id" and g.examples[0].bot_quote == "bot reply"


def test_examples_are_capped_and_deterministic():
    r = build(h=[h_result(cid, claim(2)) for cid in ["c3", "c1", "c2"]])
    assert [e.conversation_id for e in r.groups[0].examples] == ["c1", "c2"]


def test_parse_policy_rules_keeps_first_sentence():
    text = "- R1. Asks for a human. Escalate in the same turn.\n- R8. Policy questions.\nOther line"
    assert parse_policy_rules(text) == {"R1": "Asks for a human.", "R8": "Policy questions."}
