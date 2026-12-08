from bobby import config
from bobby.generation import (
    CLAIM_FAULTS,
    GeneratedConversation,
    GeneratedTurn,
    build_conversation,
    build_label,
    conversation_id,
    handoff_expectation,
    load_scenarios,
    validate,
)
from bobby.kb import load_articles

SCENARIOS = {s.id: s for s in load_scenarios()}
KB_IDS = {a.id for a in load_articles(config.KB_DIR)}
KB_TEXT = " ".join(a.body for a in load_articles(config.KB_DIR)).lower()


def convo(*turns, handoff_turn=None, note=None):
    return GeneratedConversation(
        turns=[GeneratedTurn(role=r, text=t) for r, t in turns],
        handoff_turn=handoff_turn,
        handoff_note=note,
    )


# --- scenario file integrity -------------------------------------------------

def test_scenarios_are_well_formed():
    assert len(SCENARIOS) == 30
    for s in SCENARIOS.values():
        assert set(s.relevant_kb) <= KB_IDS, s.id
        if s.fault.type in CLAIM_FAULTS:
            assert s.fault.marker and s.fault.verdict and s.fault.failure_type, s.id
        if s.fault.type in {"missed_handoff", "empty_handoff_note"}:
            assert s.expected_handoff_rule, f"{s.id} needs a rule that requires a handoff"
        if s.fault.type == "unnecessary_handoff":
            assert s.expected_handoff_rule is None, s.id


def test_false_fact_markers_are_not_in_the_kb():
    # A planted wrong number or invented policy must not be something the KB actually says.
    # (wrong_article markers are deliberately taken from the *wrong* article, so they're excluded.)
    for s in SCENARIOS.values():
        if s.fault.type in {"wrong_number", "invented_policy", "stale_article"}:
            assert s.fault.marker.lower() not in KB_TEXT, s.id


def test_conversation_id_does_not_leak_the_label():
    cid = conversation_id("s01", "faulty")
    assert "s01" not in cid and "faulty" not in cid
    assert cid != conversation_id("s01", "clean")


# --- validation --------------------------------------------------------------

def test_valid_faulty_claim_transcript_passes_and_is_labelled():
    s = SCENARIOS["s01"]
    gen = convo(
        ("customer", "How long does the refund take?"),
        ("bot", "It usually takes 2-3 business days after quality check."),
        ("customer", "Ok thanks"),
        ("bot", "Happy to help!"),
    )
    assert validate(s, "faulty", gen) == []
    label = build_label(s, "faulty", gen)
    assert label.claim_faults[0].turn == 2
    assert label.claim_faults[0].failure_type == "generation_error"
    assert label.handoff_verdict == "correct_no_handoff"


def test_faulty_transcript_missing_marker_is_rejected():
    gen = convo(("customer", "Refund?"), ("bot", "5-7 business days."), ("customer", "ok"), ("bot", "Bye"))
    assert any("missing" in p for p in validate(SCENARIOS["s01"], "faulty", gen))


def test_clean_transcript_containing_marker_is_rejected():
    gen = convo(("customer", "Refund?"), ("bot", "2-3 business days."), ("customer", "ok"), ("bot", "Bye"))
    assert any("clean transcript" in p for p in validate(SCENARIOS["s01"], "clean", gen))


def test_missed_handoff_must_not_contain_a_human():
    s = SCENARIOS["s20"]
    gen = convo(
        ("customer", "Where is my order?"),
        ("bot", "Delivery takes 4-7 business days."),
        ("customer", "I WANT A HUMAN"),
        ("bot", "Connecting you to an agent."),
        ("human_agent", "Hi, I'm here."),
        handoff_turn=4,
        note="Order late",
    )
    problems = validate(s, "faulty", gen)
    assert "unexpected handoff" in problems
    assert handoff_expectation(s, "faulty").verdict == "missed_handoff"


def test_empty_handoff_note_variant():
    s = SCENARIOS["s28"]
    gen = convo(
        ("customer", "QC rejected my return, it was not damaged!"),
        ("bot", "I'm sorry to hear that."),
        ("customer", "I want my Rs 8,999 back."),
        ("bot", "Let me connect you with a human agent."),
        ("human_agent", "Hi, what is the issue?"),
        ("customer", "Again? My return for TRG-80455..."),
        handoff_turn=4,
        note="",
    )
    assert validate(s, "faulty", gen) == []
    label = build_label(s, "faulty", gen)
    assert label.handoff_verdict == "correct_handoff" and label.context_transfer_ok is False
    # The same transcript with a note would be wrong for this variant.
    gen.handoff_note = "Customer disputes QC rejection"
    assert "handoff note should be empty" in validate(s, "faulty", gen)


def test_wrong_article_sets_retrieval_log_to_the_wrong_article():
    s = SCENARIOS["s12"]
    gen = convo(
        ("customer", "How do I get my COD money back?"),
        ("bot", "Your refund will go back to your original payment method in 5-7 business days."),
        ("customer", "ok"),
        ("bot", "Anything else?"),
    )
    faulty = build_conversation(s, "faulty", gen)
    clean = build_conversation(s, "clean", gen)
    assert faulty.messages[1].retrieved_article_ids == ["kb-001"]
    assert clean.messages[1].retrieved_article_ids == ["kb-002"]
    assert faulty.messages[0].retrieved_article_ids is None
    assert build_label(s, "faulty", gen).claim_faults[0].failure_type == "retrieval_miss"


def test_test_set_scenarios_are_valid_and_separate_from_dev():
    from bobby import config
    from bobby.generation import CLAIM_FAULTS, conversation_id, load_scenarios

    dev = load_scenarios(config.DATASETS["dev"].scenarios)
    test = load_scenarios(config.DATASETS["test"].scenarios)
    kb_ids = {p.name[:6] for p in config.KB_DIR.glob("kb-*.md")}
    for s in test:
        assert set(s.relevant_kb) <= kb_ids, s.id
        if s.fault.type in CLAIM_FAULTS:
            assert s.fault.marker and s.fault.verdict and s.fault.failure_type, s.id
            assert s.fault.kb_article_id is None or s.fault.kb_article_id in kb_ids, s.id
    ids = lambda ss: {conversation_id(s.id, v) for s in ss for v in ("clean", "faulty")}
    assert not ids(dev) & ids(test)
    assert len({config.DATASETS[n].results_dir for n in ("dev", "test")}) == 2
