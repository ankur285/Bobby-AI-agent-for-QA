"""Paths, model settings and prices. Values that change per environment come from .env."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
KB_DIR = DATA_DIR / "kb"
STALE_KB_DIR = DATA_DIR / "kb_stale"
POLICY_PATH = DATA_DIR / "escalation_policy.md"
SCENARIOS_PATH = DATA_DIR / "scenarios.json"

# Graders only ever read CONVERSATIONS_PATH. LABELS_PATH is the answer key.
CONVERSATIONS_PATH = DATA_DIR / "conversations.jsonl"
LABELS_PATH = DATA_DIR / "labels.jsonl"
# Answer key with Ank's review rulings applied (built by scripts/apply_review.py). LABELS_PATH stays untouched,
# so strict and post-review numbers can be reported side by side.
REVIEWED_LABELS_PATH = DATA_DIR / "labels-reviewed.jsonl"
REVIEW_SHEET_PATH = ROOT / "review" / "answer-key-review.md"

BOT_ID = "tarang-support-bot"

RESULTS_DIR = ROOT / "results"


def results_path(grader_version: str) -> Path:
    """One results file per grader version, so runs from different versions are never mixed."""
    return RESULTS_DIR / f"{grader_version}.jsonl"


@dataclass(frozen=True)
class Dataset:
    """Where one dataset's inputs, answer key and grader results live.

    "dev" is the original 60 conversations; the graders were tuned on it. "test" is a held-out set generated after
    the graders were frozen, so its numbers measure how well they generalise.
    """
    name: str
    scenarios: Path
    conversations: Path
    labels: Path
    results_dir: Path
    reviewed_labels: Path  # answer key with Ank's review rulings applied
    review_sheet: Path

    def results_path(self, grader_version: str) -> Path:
        return self.results_dir / f"{grader_version}.jsonl"


TEST_DIR = DATA_DIR / "test"
DATASETS = {
    "dev": Dataset("dev", SCENARIOS_PATH, CONVERSATIONS_PATH, LABELS_PATH, RESULTS_DIR,
                   REVIEWED_LABELS_PATH, REVIEW_SHEET_PATH),
    "test": Dataset("test", TEST_DIR / "scenarios.json", TEST_DIR / "conversations.jsonl", TEST_DIR / "labels.jsonl",
                    RESULTS_DIR / "test", TEST_DIR / "labels-reviewed.jsonl",
                    ROOT / "review" / "test-answer-key-review.md"),
}

# Improvement report: who owns each issue type, what the fix usually is, and how urgent it is.
# priority: lower number = fix first. Missed handoffs come first because the customer is left stuck.
ISSUE_ROUTING = {
    "missed_handoff": {
        "owner": "Conversation design / escalation policy",
        "fix": "Bot should have handed off to a human but didn't. Tighten the handoff trigger for this rule.",
        "priority": 0,
    },
    "generation_error": {
        "owner": "Bot builder: prompt / model",
        "fix": "Bot had the right article but answered wrongly. Fix the prompt or add guardrails for this topic.",
        "priority": 1,
    },
    "retrieval_miss": {
        "owner": "Bot builder: retrieval",
        "fix": "Bot fetched the wrong article. Tune search so this article is retrieved for these questions.",
        "priority": 1,
    },
    "kb_gap": {
        "owner": "Content / KB team",
        "fix": "Bot stated something the KB doesn't cover. Add or clarify the article, or tell the bot not to answer.",
        "priority": 1,
    },
    "late_handoff": {
        "owner": "Conversation design / escalation policy",
        "fix": "Bot handed off, but later than the policy allows. Make the trigger fire earlier.",
        "priority": 2,
    },
    "handoff_context": {
        "owner": "Bot builder: handoff integration",
        "fix": "Handoff note left out required context, so the agent or customer had to repeat work.",
        "priority": 2,
    },
    "unnecessary_handoff": {
        "owner": "Conversation design / escalation policy",
        "fix": "Bot handed off a question the KB answers. Costs agent time; let the bot answer.",
        "priority": 3,
    },
    "unclassified": {
        "owner": "Needs triage",
        "fix": "Grader couldn't tell retrieval from generation (no retrieval log). Check by hand.",
        "priority": 4,
    },
}
REPORT_EXAMPLES_PER_GROUP = 2
REPORT_TOP_N = 5

GENERATOR_MODEL = os.getenv("BOBBY_GENERATOR_MODEL", "claude-opus-5-5")
GENERATOR_EFFORT = os.getenv("BOBBY_GENERATOR_EFFORT", "medium")
GENERATOR_MAX_ATTEMPTS = 3

# Hallucination grader: a cheap model pulls out claims, a stronger one judges them.
EXTRACTOR_MODEL = os.getenv("BOBBY_EXTRACTOR_MODEL", "claude-haiku-5-5")
EXTRACTOR_EFFORT = os.getenv("BOBBY_EXTRACTOR_EFFORT", "low")
VERIFIER_MODEL = os.getenv("BOBBY_VERIFIER_MODEL", "claude-opus-5-5")
VERIFIER_EFFORT = os.getenv("BOBBY_VERIFIER_EFFORT", "medium")

# Handoff grader (runs through the Batch API at 50% price).
HANDOFF_MODEL = os.getenv("BOBBY_HANDOFF_MODEL", "claude-opus-5-5")
HANDOFF_EFFORT = os.getenv("BOBBY_HANDOFF_EFFORT", "medium")

# USD per million tokens, for cost reporting only (list prices, Oct 2026).
_PRICES = {
    "claude-opus-5-5": {"input": 4.00, "output": 20.00, "cache_write": 5.00, "cache_read": 0.20},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_write": 2.50, "cache_read": 0.20},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_write": 0.125, "cache_read": 0.01},
}


def prices_for(model: str) -> dict[str, float]:
    """Prices for a model; unknown models are priced as Opus 5.5 so cost is never under-reported."""
    return _PRICES.get(model, _PRICES["claude-opus-5-5"])
