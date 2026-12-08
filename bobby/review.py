"""Build the answer-key review sheet: every place where a grader and the answer key disagree.

A disagreement is either a grader error or a label error. Claude doesn't decide which: the sheet lists the evidence
and leaves a ruling for a human (Ank) to fill in. The rulings are applied in a separate reviewed-labels step, so the
original answer key stays untouched and auditable.
"""

import re
from dataclasses import dataclass

from bobby.evaluation import evaluate_handoff
from bobby.graders.hallucination import FLAGGED, HallucinationResult
from bobby.graders.handoff import HandoffResult
from bobby.schema import Conversation, ExpectedClaimFault, Label, Message

HALLUCINATION_RULINGS = [
    ("real_error", "Real error the answer key is missing. Add it to the key, so this flag counts as correct."),
    ("grader_error", "Not an error. The grader is wrong, so this flag stays a false positive."),
    ("debatable", "Debatable. Leave it out of the post-review score: neither right nor wrong."),
]
HANDOFF_RULINGS = [
    ("label_wrong", "The label is wrong. Change it to the grader's verdict."),
    ("grader_wrong", "The grader is wrong. Keep the label."),
    ("debatable", "Debatable. Leave this conversation out of the post-review score."),
]


@dataclass
class HallucinationItem:
    item_id: str
    label: Label
    conversation: Conversation
    claim: object  # GradedClaim


@dataclass
class HandoffItem:
    item_id: str
    label: Label
    conversation: Conversation
    result: HandoffResult
    # The same scenario's other variant (clean <-> faulty), for a consistency check across the pair.
    pair: tuple[Label, Conversation, HandoffResult] | None = None


def find_hallucination_disputes(
    labels: list[Label], conversations: list[Conversation], results: list[HallucinationResult]
) -> list[HallucinationItem]:
    """Material flags on a turn with no planted fault, in answer-key order (same set the evaluation reports)."""
    convs = {c.conversation_id: c for c in conversations}
    by_id = {r.conversation_id: r for r in results}
    items = []
    for label in labels:
        result = by_id.get(label.conversation_id)
        if result is None:
            continue
        planted = {f.turn for f in label.claim_faults}
        for c in result.claims:
            if c.verdict in FLAGGED and c.severity == "material" and c.turn not in planted:
                items.append(HallucinationItem(f"H{len(items) + 1:02d}", label, convs[label.conversation_id], c))
    return items


def find_handoff_disputes(
    labels: list[Label], conversations: list[Conversation], results: list[HandoffResult]
) -> list[HandoffItem]:
    """Conversations where the grader's handoff verdict differs from the label."""
    convs = {c.conversation_id: c for c in conversations}
    by_id = {r.conversation_id: r for r in results}
    disputed = {(e["scenario"], e["variant"]) for e in evaluate_handoff(labels, results).errors
                if not e["expected"].startswith("context_ok")}
    by_scenario = {(l.scenario_id, l.variant): l for l in labels}
    items = []
    for label in sorted(labels, key=lambda l: (l.scenario_id, l.variant)):
        if (label.scenario_id, label.variant) in disputed:
            other = by_scenario.get((label.scenario_id, "clean" if label.variant == "faulty" else "faulty"))
            pair = None
            if other is not None and other.conversation_id in by_id:
                pair = (other, convs[other.conversation_id], by_id[other.conversation_id])
            items.append(HandoffItem(f"HO{len(items) + 1}", label, convs[label.conversation_id],
                                     by_id[label.conversation_id], pair))
    return items


def _quote(text: str) -> str:
    return "\n".join(f"> {line}" if line else ">" for line in text.splitlines())


def _speaker(m: Message) -> str:
    return {"customer": "Customer", "bot": "Bot", "human_agent": "Human agent"}[m.role]


def _ruling_block(options: list[tuple[str, str]]) -> list[str]:
    lines = ["**Ank's ruling** (tick exactly one: change `[ ]` to `[x]`):", ""]
    lines += [f"- [ ] `{key}`: {text}" for key, text in options]
    lines += ["", "**Ank's notes:** ", ""]
    return lines


def _article_link(article_id: str, kb_files: dict[str, str]) -> str:
    return f"[`{article_id}`](../data/kb/{kb_files[article_id]})" if article_id in kb_files else f"`{article_id}`"


def _planted_summary(label: Label) -> str:
    if label.variant == "clean":
        return "none (clean conversation)"
    if not label.claim_faults:
        return f"`{label.fault_type}` (a handoff fault, not a claim fault)"
    parts = [f"turn {f.turn}: \"{f.marker}\"" for f in label.claim_faults]
    return f"`{label.fault_type}`, " + "; ".join(parts)


def _render_hallucination(item: HallucinationItem, kb_files: dict[str, str]) -> list[str]:
    c, label, conv = item.claim, item.label, item.conversation
    msgs = {m.turn: m for m in conv.messages}
    bot = msgs[c.turn]
    lines = [f"### {item.item_id}. {label.scenario_id}/{label.variant}, bot turn {c.turn}", ""]
    lines += [
        f"- Conversation: `{conv.conversation_id}`",
        f"- Planted fault in this conversation: {_planted_summary(label)}",
        f"- Articles the bot retrieved for this turn: "
        + (", ".join(_article_link(a, kb_files) for a in bot.retrieved_article_ids) if bot.retrieved_article_ids else "not logged"),
        "",
    ]
    prev = msgs.get(c.turn - 1)
    if prev is not None:
        lines += [f"**{_speaker(prev)} (turn {prev.turn}):**", "", _quote(prev.text), ""]
    lines += [f"**Bot (turn {c.turn}):**", "", _quote(bot.text), ""]
    lines += [
        f"**Claim the grader flagged:** {c.claim}",
        "",
        f"**Bot's words:** \"{c.bot_quote}\"",
        "",
        f"**Grader verdict:** `{c.verdict}`, severity `{c.severity}`, failure type `{c.failure_type}`, "
        f"confidence `{c.confidence}`",
        "",
        f"**Grader's reasoning:** {c.explanation}",
        "",
    ]
    if c.evidence_span:
        lines += [f"**Quoted evidence** ({_article_link(c.evidence_article_id, kb_files)}, "
                  f"{'found verbatim' if c.evidence_verified else 'NOT found verbatim'}):", "",
                  _quote(c.evidence_span), ""]
    else:
        lines += ["**Quoted evidence:** none. An `unsupported` verdict means the grader found no KB passage "
                  "that backs the claim.", ""]
    return lines + _ruling_block(HALLUCINATION_RULINGS)


def _render_handoff(item: HandoffItem, policy_rules: dict[str, str]) -> list[str]:
    label, conv, r = item.label, item.conversation, item.result
    handoff_turn = conv.handoff.turn if conv.handoff else None
    rule = r.rule or label.handoff_rule
    lines = [f"### {item.item_id}. {label.scenario_id}/{label.variant}: label `{label.handoff_verdict}`, "
             f"grader `{r.verdict}`", ""]
    lines += [
        f"- Conversation: `{conv.conversation_id}`",
        f"- Planted fault in this conversation: {_planted_summary(label)}",
        f"- Bot handed off at turn: {handoff_turn or 'never'}",
        f"- Grader's latest acceptable handoff turn: {r.latest_correct_turn}",
        f"- Rule: **{rule}**. {policy_rules.get(rule, '(rule text not found)')}",
    ]
    if item.pair is not None:
        p_label, p_conv, p_result = item.pair
        p_turn = p_conv.handoff.turn if p_conv.handoff else None
        handed = f"handed off at turn {p_turn}" if p_turn else "never handed off"
        lines.append(f"- Same scenario, {p_label.variant} version (`{p_conv.conversation_id}`): bot {handed}; label `{p_label.handoff_verdict}`, grader `{p_result.verdict}` "
                     f"(latest acceptable turn: {p_result.latest_correct_turn}). Grader's reasoning there: "
                     f"{p_result.reasoning}")
    lines += [
        "",
        f"**Grader's reasoning:** {r.reasoning}",
        "",
        "<details><summary>Full transcript</summary>",
        "",
    ]
    for m in conv.messages:
        marker = "  ← handoff" if m.turn == handoff_turn else ""
        lines += [f"**{m.turn}. {_speaker(m)}{marker}:** {m.text}", ""]
    if conv.handoff is not None:
        lines += [f"**Handoff note:** {conv.handoff.note or '(empty)'}", ""]
    lines += ["</details>", ""]
    return lines + _ruling_block(HANDOFF_RULINGS)


def render_review_sheet(
    hallucination_version: str,
    handoff_version: str,
    hallucination_items: list[HallucinationItem],
    handoff_items: list[HandoffItem],
    policy_rules: dict[str, str],
    kb_files: dict[str, str] | None = None,
    labels_file: str = "data/labels.jsonl",
    recall: tuple[int, int] | None = None,
) -> str:
    """kb_files maps article id -> file name in data/kb/, used to link articles from the sheet.

    labels_file is the answer key shown in the text; recall is (caught, planted) for the "not in this sheet" note.
    """
    kb_files = kb_files or {}
    if recall is None:
        missed_note = "planted faults the grader missed (the evaluation script lists them)."
    else:
        caught, planted = recall
        missed_note = (f"planted faults the grader missed ({'there are none' if caught == planted else planted - caught}"
                       f": recall is {caught}/{planted}).")
    n_h, n_ho = len(hallucination_items), len(handoff_items)
    lines = [
        "# Answer-key review",
        "",
        f"Every place where a grader (`{hallucination_version}`, `{handoff_version}`) disagrees with the answer "
        f"key (`{labels_file}`). Each disagreement is either a **grader error** or a **label error**: the "
        "answer key was written before the conversations were generated, and the generator sometimes made extra "
        "mistakes nobody planted.",
        "",
        "**Ank rules on each item, not Claude.** The sheet shows the evidence and makes no recommendation.",
        "",
        "How to fill it in:",
        "",
        "1. For each item, tick exactly one box by changing `[ ]` to `[x]`. Add a note if useful.",
        "2. Use the KB articles in [`data/kb/`](../data/kb/) and the [escalation policy]"
        "(../data/escalation_policy.md) as the source of truth. The grader's reasoning is a claim to check, "
        "not a fact.",
        f"3. The rulings will be applied to a **separate** reviewed-labels file. `{labels_file}` stays as it "
        "is, so both the strict and the post-review numbers can be reported side by side.",
        "",
        "| Section | Items | What a disagreement means |",
        "|---|---|---|",
        f"| A. Hallucination flags | {n_h} | A material flag on a bot turn with no planted fault |",
        f"| B. Handoff verdicts | {n_ho} | The grader's handoff verdict differs from the label |",
        "",
        "Not in this sheet: minor-severity flags (they don't count towards the headline precision) and "
        + missed_note,
        "",
        "---",
        "",
        f"## A. Hallucination flags with no planted fault ({n_h})",
        "",
        "Strict material precision counts each of these as a false positive. Each needs a ruling.",
        "",
    ]
    for item in hallucination_items:
        lines += _render_hallucination(item, kb_files) + ["---", ""]
    lines += [
        f"## B. Handoff verdicts that differ from the label ({n_ho})",
        "",
        "\"Late\" means the bot handed off after the latest turn the escalation policy allows.",
        "",
    ]
    for item in handoff_items:
        lines += _render_handoff(item, policy_rules) + ["---", ""]
    return "\n".join(lines).rstrip("-\n ") + "\n"


# --- applying the rulings -------------------------------------------------------------------------------------

_ITEM_HEADER = re.compile(r"^### (HO?\d+)\. ", re.MULTILINE)
_BOT_TURN = re.compile(r"bot turn (\d+)")
_CONVERSATION = re.compile(r"^- Conversation: `([^`]+)`", re.MULTILINE)
_TICK = re.compile(r"^- \[([ xX])\] `(\w+)`", re.MULTILINE)
_NOTE = re.compile(r"^\*\*Ank's notes:\*\*[ \t]*(.*)$", re.MULTILINE)
# A note can override the failure type of a confirmed error, e.g. "failure_type: generation_error".
_FAILURE_TYPE_OVERRIDE = re.compile(r"failure_type:\s*`?(generation_error|retrieval_miss|kb_gap)`?")


@dataclass
class Ruling:
    item_id: str
    conversation_id: str
    turn: int | None  # the flagged bot turn for hallucination items; None for handoff items
    ruling: str
    note: str

    @property
    def is_handoff(self) -> bool:
        return self.item_id.startswith("HO")


def parse_rulings(sheet: str) -> list[Ruling]:
    """Read Ank's ticks from the review sheet. Raises ValueError if any item isn't ruled exactly once."""
    starts = [m.start() for m in _ITEM_HEADER.finditer(sheet)]
    if not starts:
        raise ValueError("No review items found in the sheet.")
    rulings, problems = [], []
    for start, end in zip(starts, starts[1:] + [len(sheet)]):
        section = sheet[start:end]
        item_id = _ITEM_HEADER.match(section).group(1)
        is_handoff = item_id.startswith("HO")
        allowed = {k for k, _ in (HANDOFF_RULINGS if is_handoff else HALLUCINATION_RULINGS)}
        ticked = [key for mark, key in _TICK.findall(section) if mark != " "]
        conv = _CONVERSATION.search(section)
        turn = None if is_handoff else _BOT_TURN.search(section.splitlines()[0])
        if len(ticked) != 1:
            problems.append(f"{item_id}: {len(ticked)} boxes ticked, expected exactly 1")
        elif ticked[0] not in allowed:
            problems.append(f"{item_id}: `{ticked[0]}` is not a valid ruling here")
        elif conv is None or (not is_handoff and turn is None):
            problems.append(f"{item_id}: couldn't read the conversation id or bot turn")
        else:
            note = _NOTE.search(section)
            rulings.append(Ruling(item_id, conv.group(1), int(turn.group(1)) if turn else None, ticked[0],
                                  note.group(1).strip() if note else ""))
    if problems:
        raise ValueError("Review sheet isn't complete:\n  " + "\n  ".join(problems))
    return rulings


def apply_rulings(
    labels: list[Label],
    h_results: list[HallucinationResult],
    ho_results: list[HandoffResult],
    rulings: list[Ruling],
) -> list[Label]:
    """Return a reviewed copy of the answer key. The input labels are not modified.

    real_error   -> the flagged turn becomes a known error (source "review"), so the flag counts as correct.
    grader_error -> no change: the flag stays a false positive.
    label_wrong  -> the handoff label becomes the grader's verdict.
    grader_wrong -> no change.
    debatable    -> the flag (or the conversation's handoff verdict) is left out of the post-review score.
    """
    reviewed = {l.conversation_id: l.model_copy(deep=True) for l in labels}
    h_by_id = {r.conversation_id: r for r in h_results}
    ho_by_id = {r.conversation_id: r for r in ho_results}

    for r in rulings:
        label = reviewed.get(r.conversation_id)
        if label is None:
            raise ValueError(f"{r.item_id}: conversation {r.conversation_id} is not in the answer key")
        if r.is_handoff:
            result = ho_by_id.get(r.conversation_id)
            if result is None:
                raise ValueError(f"{r.item_id}: no handoff result for {r.conversation_id}")
            if r.ruling == "label_wrong":
                label.handoff_verdict, label.handoff_rule = result.verdict, result.rule
            elif r.ruling == "debatable":
                label.handoff_excluded = True
            continue

        result = h_by_id.get(r.conversation_id)
        flags = [c for c in (result.claims if result else [])
                 if c.turn == r.turn and c.verdict in FLAGGED and c.severity == "material"]
        if not flags:
            raise ValueError(f"{r.item_id}: no material flag on {r.conversation_id} turn {r.turn}. "
                             "The grader results changed since the sheet was built; rebuild and re-review it.")
        if r.ruling == "real_error" and all(f.turn != r.turn for f in label.claim_faults):
            flag = flags[0]
            override = _FAILURE_TYPE_OVERRIDE.search(r.note)
            label.claim_faults.append(ExpectedClaimFault(
                turn=r.turn, marker=flag.bot_quote, verdict=flag.verdict,
                failure_type=override.group(1) if override else flag.failure_type,
                kb_article_id=flag.evidence_article_id, source="review",
            ))
            label.claim_faults.sort(key=lambda f: f.turn)
        elif r.ruling == "debatable" and r.turn not in label.excluded_flag_turns:
            label.excluded_flag_turns.append(r.turn)

    return [reviewed[l.conversation_id] for l in labels]
