"""Data loading for the Streamlit UI. No Streamlit imports here, so it can be tested on its own.

The UI only reads saved files: grader results, conversations, KB, policy and (for synthetic data)
the answer key. It never calls the API.
"""

import re
from dataclasses import dataclass, field

from bobby import config
from bobby.graders.hallucination import FLAGGED, GradedClaim, HallucinationResult
from bobby.graders.handoff import HandoffResult
from bobby.jsonl import read_jsonl
from bobby.kb import Article, load_articles
from bobby.report import Report, build_report, parse_policy_rules
from bobby.schema import Conversation, Label


@dataclass
class Bundle:
    hallucination_version: str | None
    handoff_version: str | None
    conversations: dict[str, Conversation]
    hallucination: dict[str, HallucinationResult]
    handoff: dict[str, HandoffResult]
    labels: dict[str, Label]  # empty for real (unlabelled) data
    articles: dict[str, Article]
    policy_rules: dict[str, str]
    report: Report
    issue_conversation_ids: set[str] = field(default_factory=set)
    reviewed_labels: dict[str, Label] = field(default_factory=dict)  # answer key after Ank's review, if built


@dataclass
class ConversationSummary:
    conversation_id: str
    material_flags: int
    minor_flags: int
    handoff_verdict: str | None
    has_issue: bool


def available_versions(grader: str) -> list[str]:
    """Saved result versions for one grader ('hallucination' or 'handoff'), oldest first."""
    def version_number(name: str) -> int:
        m = re.search(r"-v(\d+)$", name)
        return int(m.group(1)) if m else -1

    names = [p.stem for p in config.RESULTS_DIR.glob(f"{grader}-v*.jsonl")]
    return sorted(names, key=version_number)


def load_bundle(hallucination_version: str | None, handoff_version: str | None) -> Bundle:
    h = read_jsonl(config.results_path(hallucination_version), HallucinationResult) if hallucination_version else []
    ho = read_jsonl(config.results_path(handoff_version), HandoffResult) if handoff_version else []
    conversations = read_jsonl(config.CONVERSATIONS_PATH, Conversation)
    articles = load_articles(config.KB_DIR)
    rules = parse_policy_rules(config.POLICY_PATH.read_text(encoding="utf-8"))
    labels = read_jsonl(config.LABELS_PATH, Label) if config.LABELS_PATH.exists() else []
    reviewed = (read_jsonl(config.REVIEWED_LABELS_PATH, Label)
                if labels and config.REVIEWED_LABELS_PATH.exists() else [])

    report = build_report(h, ho, conversations, articles, rules)
    issue_ids = set().union(*(g.conversation_ids for g in report.groups)) if report.groups else set()
    return Bundle(
        hallucination_version=hallucination_version,
        handoff_version=handoff_version,
        conversations={c.conversation_id: c for c in conversations},
        hallucination={r.conversation_id: r for r in h},
        handoff={r.conversation_id: r for r in ho},
        labels={l.conversation_id: l for l in labels},
        articles={a.id: a for a in articles},
        policy_rules=rules,
        report=report,
        issue_conversation_ids=issue_ids,
        reviewed_labels={l.conversation_id: l for l in reviewed},
    )


@dataclass
class EvalSet:
    """Saved grader results and answer keys for one labelled dataset, for accuracy scoring only."""
    labels: list[Label]
    reviewed_labels: list[Label]
    hallucination: list[HallucinationResult]
    handoff: list[HandoffResult]


def load_eval_set(dataset: str, hallucination_version: str | None, handoff_version: str | None) -> EvalSet | None:
    """Load a dataset's answer keys and results. None if it has no answer key or no results for these versions."""
    ds = config.DATASETS[dataset]
    if not ds.labels.exists():
        return None
    h_path = ds.results_path(hallucination_version) if hallucination_version else None
    ho_path = ds.results_path(handoff_version) if handoff_version else None
    h = read_jsonl(h_path, HallucinationResult) if h_path and h_path.exists() else []
    ho = read_jsonl(ho_path, HandoffResult) if ho_path and ho_path.exists() else []
    if not h and not ho:
        return None
    reviewed = read_jsonl(ds.reviewed_labels, Label) if ds.reviewed_labels.exists() else []
    return EvalSet(read_jsonl(ds.labels, Label), reviewed, h, ho)


def flagged_claims_by_turn(result: HallucinationResult | None) -> dict[int, list[GradedClaim]]:
    out: dict[int, list[GradedClaim]] = {}
    if result is None:
        return out
    for c in result.claims:
        if c.verdict in FLAGGED or c.verdict == "needs_review":
            out.setdefault(c.turn, []).append(c)
    return out


def summarize(bundle: Bundle, conversation_id: str) -> ConversationSummary:
    h = bundle.hallucination.get(conversation_id)
    flags = [c for c in h.claims if c.verdict in FLAGGED] if h else []
    ho = bundle.handoff.get(conversation_id)
    return ConversationSummary(
        conversation_id=conversation_id,
        material_flags=sum(c.severity != "minor" for c in flags),
        minor_flags=sum(c.severity == "minor" for c in flags),
        handoff_verdict=ho.verdict if ho else None,
        has_issue=conversation_id in bundle.issue_conversation_ids,
    )


def total_cost(bundle: Bundle) -> float:
    return sum(r.cost_usd for r in bundle.hallucination.values()) + sum(r.cost_usd for r in bundle.handoff.values())
