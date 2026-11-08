"""Paths, model settings and prices. Values that change per environment come from .env."""

import os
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

BOT_ID = "tarang-support-bot"

RESULTS_DIR = ROOT / "results"


def results_path(grader_version: str) -> Path:
    """One results file per grader version, so runs from different versions are never mixed."""
    return RESULTS_DIR / f"{grader_version}.jsonl"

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
