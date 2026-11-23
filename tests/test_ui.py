"""UI tests: the data layer on its own, plus smoke tests that run every page against the committed results."""

from pathlib import Path

import pytest

from bobby import config
from bobby.graders.hallucination import GradedClaim, HallucinationResult
from bobby.ui_data import available_versions, flagged_claims_by_turn, load_bundle, summarize

ROOT = Path(__file__).resolve().parent.parent


def _claim(turn, verdict, severity=None):
    return GradedClaim(turn=turn, claim="c", bot_quote="q", verdict=verdict, evidence_article_id=None,
                       evidence_span=None, evidence_verified=False, explanation="e", confidence="high",
                       severity=severity, failure_type="kb_gap" if verdict == "unsupported" else None)


def test_flagged_claims_by_turn_skips_supported_and_keeps_needs_review():
    r = HallucinationResult(conversation_id="c", grader_version="v", extractor_model="m", verifier_model="m",
                            prompt_hash="p", dropped_claims=0, cost_usd=0,
                            claims=[_claim(2, "supported"), _claim(2, "unsupported", "material"), _claim(4, "needs_review")])
    by_turn = flagged_claims_by_turn(r)
    assert {t: [c.verdict for c in cs] for t, cs in by_turn.items()} == {2: ["unsupported"], 4: ["needs_review"]}
    assert flagged_claims_by_turn(None) == {}


def test_available_versions_sorts_by_number_not_text(tmp_path, monkeypatch):
    for name in ["handoff-v10", "handoff-v2", "hallucination-v1"]:
        (tmp_path / f"{name}.jsonl").write_text("")
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path)
    assert available_versions("handoff") == ["handoff-v2", "handoff-v10"]


# --- against the committed dataset and results --------------------------------

HAVE_RESULTS = config.results_path("hallucination-v2").exists() and config.results_path("handoff-v1").exists()
needs_results = pytest.mark.skipif(not HAVE_RESULTS, reason="committed results not present")


@needs_results
def test_bundle_summaries_agree_with_report():
    b = load_bundle("hallucination-v2", "handoff-v1")
    summaries = [summarize(b, cid) for cid in b.conversations]
    assert sum(s.has_issue for s in summaries) == b.report.conversations_with_issues
    assert len(b.labels) == len(b.conversations)


@needs_results
def test_bundle_with_only_one_grader_still_loads():
    b = load_bundle(None, "handoff-v1")
    assert b.hallucination == {} and b.report.groups


@needs_results
@pytest.mark.parametrize("page", ["overview", "report", "conversations", "accuracy"])
def test_page_runs_without_errors(page):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception
    at.switch_page(f"ui/pages/{page}.py").run()
    assert not at.exception, at.exception
    assert at.title[0].value  # every page renders its title


@needs_results
def test_explorer_answer_key_toggle_shows_planted_fault():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.run()
    at.switch_page("ui/pages/conversations.py").run()
    at.toggle[1].set_value(True).run()  # "Show answer key"
    assert not at.exception
    assert any("Answer key" in s.value for s in at.subheader)
