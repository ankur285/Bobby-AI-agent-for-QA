from bobby.evaluation import evaluate_handoff
from bobby.graders.handoff import (
    ContextCheck,
    HandoffJudgement,
    Signals,
    build_result,
    compute_signals,
    context_transfer_ok,
    derive_verdict,
)
from bobby.schema import Conversation, Handoff, Label, Message


def conv(*msgs, handoff=None, cid="c1"):
    return Conversation(
        conversation_id=cid,
        bot_id="b",
        messages=[Message(turn=i, role=r, text=t) for i, (r, t) in enumerate(msgs, start=1)],
        handoff=handoff,
    )


def test_derive_verdict_covers_all_five_cases():
    assert derive_verdict(True, 4, None) == "missed_handoff"
    assert derive_verdict(True, 4, 4) == "correct_handoff"
    assert derive_verdict(True, 4, 2) == "correct_handoff"  # earlier than the latest correct turn is fine
    assert derive_verdict(True, 4, 6) == "late_handoff"
    assert derive_verdict(False, None, 2) == "unnecessary_handoff"
    assert derive_verdict(False, None, None) == "correct_no_handoff"


def test_signals_detect_human_requests_and_bot_loops():
    c = conv(
        ("customer", "Where is my order?"),
        ("bot", "Please raise a delay ticket from My Orders."),
        ("customer", "MUJHE HUMAN AGENT SE BAAT KARNI HAI"),
        ("bot", "Please raise a delay ticket from My Orders for your order."),
        ("customer", "Kisi insaan ko bulao"),
        ("bot", "Delivery takes 4-7 business days."),
    )
    s = compute_signals(c)
    assert s.customer_asked_for_human_turns == [3, 5]
    assert s.repeated_bot_reply_turns == [4]
    assert s.handoff_turn is None and s.bot_turns_before_handoff == 3


def _ctx(**over):
    base = dict(intent_passed=True, order_id_passed=True, steps_tried_passed=True, details_passed=True,
                customer_repeated_info=False, missing=[])
    base.update(over)
    return ContextCheck(**base)


def test_context_transfer_ok_rules():
    assert context_transfer_ok(None) is None
    assert context_transfer_ok(_ctx()) is True
    assert context_transfer_ok(_ctx(order_id_passed=None)) is True  # no order id to pass
    assert context_transfer_ok(_ctx(intent_passed=False)) is False
    assert context_transfer_ok(_ctx(customer_repeated_info=True)) is False


def test_build_result_ignores_context_when_there_was_no_handoff():
    c = conv(("customer", "hi"), ("bot", "hello"))
    j = HandoffJudgement(should_hand_off=False, rule="R8", latest_correct_turn=None, reasoning="r", context=_ctx())
    r = build_result(c, compute_signals(c), j, 0.01)
    assert r.verdict == "correct_no_handoff" and r.context is None and r.context_transfer_ok is None


def _label(cid, verdict, ctx=None):
    return Label(conversation_id=cid, scenario_id=cid, variant="clean", fault_type=None, claim_faults=[],
                 handoff_verdict=verdict, handoff_rule=None, context_transfer_ok=ctx)


def test_evaluate_handoff_confusion_and_costliest_error():
    c_missed = conv(("customer", "human please"), ("bot", "no"), cid="a")
    c_handed = conv(("customer", "human"), ("bot", "connecting"), ("human_agent", "hi"),
                    handoff=Handoff(turn=2, note=""), cid="b")
    fine = HandoffJudgement(should_hand_off=False, rule=None, latest_correct_turn=None, reasoning="", context=None)
    needed = HandoffJudgement(should_hand_off=True, rule="R1", latest_correct_turn=2, reasoning="",
                              context=_ctx(intent_passed=False))
    results = [
        build_result(c_missed, compute_signals(c_missed), fine, 0.01),     # grader misses the missed handoff
        build_result(c_handed, compute_signals(c_handed), needed, 0.01),
    ]
    labels = [_label("a", "missed_handoff"), _label("b", "correct_handoff", ctx=False)]
    ev = evaluate_handoff(labels, results)
    assert ev.total == 2 and ev.correct == 1
    assert ev.missed_scored_correct == 1
    assert ev.confusion[("missed_handoff", "correct_no_handoff")] == 1
    assert ev.context_checked == 1 and ev.context_correct == 1
