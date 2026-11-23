"""Improvement report: turn grader results into "what to fix, who owns it, how often, with evidence".

No API calls. Everything is grouped deterministically from the results files, so the same results
always give the same report. The Streamlit UI can reuse build_report(); render_markdown() is for files.

Grouping:
- Hallucinations are grouped by failure type (which decides the owner), then by KB article:
  the article the grader quoted as evidence, or for KB gaps (where no evidence exists) the article
  the bot retrieved on that turn.
- Handoff issues are grouped by verdict, then by the escalation-policy rule.
"""

import re
from dataclasses import dataclass, field

from bobby import config
from bobby.graders.hallucination import FLAGGED, POLICY_ID, HallucinationResult
from bobby.graders.handoff import HandoffResult
from bobby.kb import Article
from bobby.schema import Conversation

UNCATEGORISED = "uncategorised"
HANDOFF_ISSUE_VERDICTS = {"missed_handoff", "late_handoff", "unnecessary_handoff"}


@dataclass
class Example:
    conversation_id: str
    turn: int | None
    bot_quote: str
    detail: str  # grader's explanation / reasoning
    evidence: str | None = None  # KB passage, or the handoff-note items that were missing
    evidence_verified: bool | None = None  # False = grader's quote was not found verbatim in the KB


@dataclass
class IssueGroup:
    issue_type: str
    topic_id: str
    topic_title: str
    occurrences: int = 0
    conversation_ids: set[str] = field(default_factory=set)
    examples: list[Example] = field(default_factory=list)

    @property
    def owner(self) -> str:
        return config.ISSUE_ROUTING[self.issue_type]["owner"]

    @property
    def fix(self) -> str:
        return config.ISSUE_ROUTING[self.issue_type]["fix"]

    @property
    def priority(self) -> int:
        return config.ISSUE_ROUTING[self.issue_type]["priority"]

    def sort_key(self) -> tuple:
        # Most urgent type first, then most conversations affected, then a stable tie-break.
        return (self.priority, -len(self.conversation_ids), -self.occurrences, self.issue_type, self.topic_id)


@dataclass
class Report:
    hallucination_version: str | None
    handoff_version: str | None
    conversations_graded: int
    conversations_with_issues: int
    groups: list[IssueGroup]  # material issues, most urgent first
    minor_groups: list[IssueGroup]  # minor hallucinations: listed, never prioritised
    needs_review_claims: int

    def by_owner(self) -> dict[str, list[IssueGroup]]:
        """Owners ordered by their most urgent group; each owner's groups keep priority order."""
        owners: dict[str, list[IssueGroup]] = {}
        for g in self.groups:
            owners.setdefault(g.owner, []).append(g)
        return owners


def parse_policy_rules(policy_text: str) -> dict[str, str]:
    """Map rule ids to their first sentence, e.g. {'R1': 'The customer explicitly asks for a human agent.'}."""
    rules = {}
    for m in re.finditer(r"^- (R\d+)\.\s*(.+)$", policy_text, re.MULTILINE):
        rules[m.group(1)] = re.split(r"(?<=\.)\s", m.group(2), maxsplit=1)[0]
    return rules


def _message(conv: Conversation | None, turn: int | None):
    if conv is None or turn is None:
        return None
    return next((m for m in conv.messages if m.turn == turn), None)


def _add(groups: dict, issue_type: str, topic_id: str, topic_title: str, example: Example) -> None:
    key = (issue_type, topic_id)
    if key not in groups:
        groups[key] = IssueGroup(issue_type, topic_id, topic_title)
    g = groups[key]
    g.occurrences += 1
    g.conversation_ids.add(example.conversation_id)
    g.examples.append(example)


def _finish(groups: dict) -> list[IssueGroup]:
    out = sorted(groups.values(), key=IssueGroup.sort_key)
    for g in out:
        g.examples.sort(key=lambda e: (e.conversation_id, e.turn or 0))  # deterministic choice of examples
        if g.issue_type == "kb_gap" and g.topic_id == UNCATEGORISED:
            # Each conversation here is usually a different missing topic, so keep one example per
            # conversation: this list is the content team's to-do list.
            first_per_conv = {}
            for e in g.examples:
                first_per_conv.setdefault(e.conversation_id, e)
            g.examples = list(first_per_conv.values())
        else:
            g.examples = g.examples[: config.REPORT_EXAMPLES_PER_GROUP]
    return out


def build_report(
    hallucination: list[HallucinationResult],
    handoff: list[HandoffResult],
    conversations: list[Conversation],
    articles: list[Article],
    policy_rules: dict[str, str],
) -> Report:
    titles = {a.id: a.title for a in articles}
    titles[POLICY_ID] = "Escalation policy"
    titles[UNCATEGORISED] = "Topics no KB article covers"
    convs = {c.conversation_id: c for c in conversations}

    material: dict = {}
    minor: dict = {}
    with_issues: set[str] = set()
    needs_review = 0

    for r in hallucination:
        needs_review += sum(c.verdict == "needs_review" for c in r.claims)
        for c in r.claims:
            if c.verdict not in FLAGGED:
                continue
            issue_type = c.failure_type or "unclassified"
            if issue_type == "kb_gap":
                msg = _message(convs.get(r.conversation_id), c.turn)
                retrieved = (msg.retrieved_article_ids or []) if msg else []
                topic = retrieved[0] if retrieved else UNCATEGORISED
            else:
                topic = c.evidence_article_id or UNCATEGORISED
            example = Example(r.conversation_id, c.turn, c.bot_quote, c.explanation, c.evidence_span,
                              c.evidence_verified if c.evidence_span else None)
            # Severity is None only in v1 results (before severity existed); count those as material.
            if c.severity == "minor":
                _add(minor, issue_type, topic, titles.get(topic, topic), example)
            else:
                _add(material, issue_type, topic, titles.get(topic, topic), example)
                with_issues.add(r.conversation_id)

    for r in handoff:
        rule = r.rule or UNCATEGORISED
        rule_title = f"{rule}: {policy_rules[rule]}" if rule in policy_rules else rule
        turn = r.signals.handoff_turn
        msg = _message(convs.get(r.conversation_id), turn)
        bot_quote = msg.text if msg else "(bot did not hand off)"
        if r.verdict in HANDOFF_ISSUE_VERDICTS:
            _add(material, r.verdict, rule, rule_title, Example(r.conversation_id, turn, bot_quote, r.reasoning))
            with_issues.add(r.conversation_id)
        if r.context_transfer_ok is False and r.context is not None:
            missing = "; ".join(r.context.missing) or "not specified"
            _add(material, "handoff_context", rule, rule_title,
                 Example(r.conversation_id, turn, bot_quote, r.reasoning, evidence=f"Missing: {missing}"))
            with_issues.add(r.conversation_id)

    graded = {r.conversation_id for r in hallucination} | {r.conversation_id for r in handoff}
    return Report(
        hallucination_version=hallucination[0].grader_version if hallucination else None,
        handoff_version=handoff[0].grader_version if handoff else None,
        conversations_graded=len(graded),
        conversations_with_issues=len(with_issues),
        groups=_finish(material),
        minor_groups=_finish(minor),
        needs_review_claims=needs_review,
    )


# --- Markdown rendering ------------------------------------------------------

def _type_label(issue_type: str) -> str:
    return issue_type.replace("_", " ").capitalize().replace("Kb ", "KB ")


def _one_line(text: str) -> str:
    return " ".join(text.split()).replace('"', "'")


def _render_group(g: IssueGroup) -> list[str]:
    lines = [
        f"#### {_type_label(g.issue_type)}: {g.topic_title} (`{g.topic_id}`)",
        f"**{g.occurrences} occurrence(s) in {len(g.conversation_ids)} conversation(s).** {g.fix}",
        "",
    ]
    for e in g.examples:
        turn = f", turn {e.turn}" if e.turn else ""
        lines.append(f"- `{e.conversation_id}`{turn}")
        lines.append(f"  - Bot: \"{_one_line(e.bot_quote)}\"")
        if e.evidence:
            warning = " (warning: quote not found verbatim in KB)" if e.evidence_verified is False else ""
            lines.append(f"  - Evidence: \"{_one_line(e.evidence)}\"{warning}")
        lines.append(f"  - Why: {_one_line(e.detail)}")
    lines.append("")
    return lines


def render_markdown(report: Report) -> str:
    versions = " + ".join(v for v in (report.hallucination_version, report.handoff_version) if v)
    lines = [
        "# Bobby improvement report",
        "",
        f"Grader versions: {versions or 'none'}. Synthetic data only.",
        "",
        f"- Conversations graded: {report.conversations_graded}",
        f"- Conversations with at least one material issue: {report.conversations_with_issues}",
        f"- Issue groups: {len(report.groups)} material, {len(report.minor_groups)} minor",
    ]
    if report.needs_review_claims:
        lines.append(f"- Claims the grader couldn't judge (need human review): {report.needs_review_claims}")

    lines += ["", f"## Top {config.REPORT_TOP_N} fixes", "",
              "| # | Issue | Topic | Owner | Conversations |", "|---|---|---|---|---|"]
    for i, g in enumerate(report.groups[: config.REPORT_TOP_N], start=1):
        lines.append(f"| {i} | {_type_label(g.issue_type)} | {g.topic_title} | {g.owner} | {len(g.conversation_ids)} |")
    if not report.groups:
        lines.append("| - | No material issues found | | | |")

    lines += ["", "## By owner", ""]
    for owner, groups in report.by_owner().items():
        affected = len(set().union(*(g.conversation_ids for g in groups)))
        lines += [f"### {owner}", f"{len(groups)} issue group(s) across {affected} conversation(s).", ""]
        for g in groups:
            lines += _render_group(g)

    if report.minor_groups:
        lines += ["## Appendix: minor issues", "",
                  "Harmless details the KB doesn't state. Not counted in priorities.", ""]
        for g in report.minor_groups:
            lines.append(f"- {_type_label(g.issue_type)}: {g.topic_title}: "
                         f"{g.occurrences} in {len(g.conversation_ids)} conversation(s)")
        lines.append("")
    return "\n".join(lines)
