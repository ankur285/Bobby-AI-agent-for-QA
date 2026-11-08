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

GENERATOR_MODEL = os.getenv("BOBBY_GENERATOR_MODEL", "claude-opus-5-5")
GENERATOR_EFFORT = os.getenv("BOBBY_GENERATOR_EFFORT", "medium")
GENERATOR_MAX_ATTEMPTS = 3

# USD per million tokens, for cost reporting only (Claude Opus 5.5 list prices, Oct 2026).
PRICE_PER_MTOK = {
    "input": 4.00,
    "output": 20.00,
    "cache_write": 5.00,
    "cache_read": 0.20,
}
