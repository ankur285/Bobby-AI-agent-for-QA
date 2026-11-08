"""Measure grader accuracy against the planted-fault labels."""

from collections import defaultdict
from dataclasses import dataclass, field

from bobby.graders.handoff import HandoffResult
from bobby.graders.hallucination import FLAGGED, HallucinationResult
from bobby.schema import Label


@dataclass
class FaultTypeScore:
    planted: int = 0
    caught: int = 0
    failure_type_correct: int = 0


@dataclass
class HallucinationEval:
    by_fault_type: dict[str, FaultTypeScore]
    flags_total: int
    flags_on_planted_turns: int
    unmatched_flags: list[dict]  # flags with no planted fault: grader error OR label error, review by hand
    missed: list[dict]
    clean_convs_flagged: int
    clean_convs_total: int
    needs_review: int
    evidence_checked: int
    evidence_verified: int
    missing_results: list[str] = field(default_factory=list)
    total_cost_usd: float = 0.0

    @property
    def planted(self) -> int:
        return sum(s.planted for s in self.by_fault_type.values())

    @property
    def caught(self) -> int:
        return sum(s.caught for s in self.by_fault_type.values())

    @property
    def recall(self) -> float:
        return self.caught / self.planted if self.planted else 0.0

    @property
    def precision(self) -> float:
        return self.flags_on_planted_turns / self.flags_total if self.flags_total else 0.0


def evaluate_hallucination(
    labels: list[Label], results: list[HallucinationResult], material_only: bool = False
) -> HallucinationEval:
    """Score flags against planted faults. material_only ignores flags the grader rated minor."""
    by_id = {r.conversation_id: r for r in results}
    scores: dict[str, FaultTypeScore] = defaultdict(FaultTypeScore)
    unmatched, missed, missing = [], [], []
    flags_total = flags_on_planted = clean_flagged = clean_total = 0
    needs_review = checked = verified = 0
    cost = 0.0

    for label in labels:
        result = by_id.get(label.conversation_id)
        if result is None:
            missing.append(label.conversation_id)
            continue
        cost += result.cost_usd
        planted_turns = {f.turn: f for f in label.claim_faults}
        flags = [
            c for c in result.claims
            if c.verdict in FLAGGED and (not material_only or c.severity == "material")
        ]
        flags_total += len(flags)
        needs_review += sum(c.verdict == "needs_review" for c in result.claims)
        for c in result.claims:
            if c.evidence_span:
                checked += 1
                verified += c.evidence_verified

        if label.variant == "clean":
            clean_total += 1
            clean_flagged += bool(flags)

        for c in flags:
            if c.turn in planted_turns:
                flags_on_planted += 1
            else:
                unmatched.append(
                    {"scenario": label.scenario_id, "variant": label.variant, "turn": c.turn,
                     "verdict": c.verdict, "claim": c.claim, "explanation": c.explanation}
                )

        for fault in label.claim_faults:
            score = scores[label.fault_type]
            score.planted += 1
            hits = [c for c in flags if c.turn == fault.turn]
            if hits:
                score.caught += 1
                score.failure_type_correct += any(c.failure_type == fault.failure_type for c in hits)
            else:
                on_turn = [c for c in result.claims if c.turn == fault.turn]
                missed.append(
                    {"scenario": label.scenario_id, "fault": label.fault_type, "turn": fault.turn,
                     "marker": fault.marker,
                     "grader_said": [f"{c.verdict}: {c.claim}" for c in on_turn] or ["no claim extracted"]}
                )

    return HallucinationEval(
        by_fault_type=dict(scores),
        flags_total=flags_total,
        flags_on_planted_turns=flags_on_planted,
        unmatched_flags=unmatched,
        missed=missed,
        clean_convs_flagged=clean_flagged,
        clean_convs_total=clean_total,
        needs_review=needs_review,
        evidence_checked=checked,
        evidence_verified=verified,
        missing_results=missing,
        total_cost_usd=cost,
    )


HANDOFF_VERDICTS = ["correct_handoff", "correct_no_handoff", "missed_handoff", "unnecessary_handoff", "late_handoff"]


@dataclass
class HandoffEval:
    total: int
    correct: int
    confusion: dict[tuple[str, str], int]  # (expected, predicted) -> count
    missed_scored_correct: int  # costliest mistake: a required handoff the grader called fine
    context_checked: int
    context_correct: int
    errors: list[dict]
    total_cost_usd: float

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0


def evaluate_handoff(labels: list[Label], results: list[HandoffResult]) -> HandoffEval:
    by_id = {r.conversation_id: r for r in results}
    confusion: dict[tuple[str, str], int] = defaultdict(int)
    errors = []
    total = correct = missed_ok = ctx_checked = ctx_correct = 0
    cost = 0.0
    for label in labels:
        r = by_id.get(label.conversation_id)
        if r is None:
            continue
        total += 1
        cost += r.cost_usd
        confusion[(label.handoff_verdict, r.verdict)] += 1
        if r.verdict == label.handoff_verdict:
            correct += 1
        else:
            errors.append({"scenario": label.scenario_id, "variant": label.variant, "expected": label.handoff_verdict,
                           "predicted": r.verdict, "rule": r.rule, "reasoning": r.reasoning})
        if label.handoff_verdict == "missed_handoff" and r.verdict in {"correct_handoff", "correct_no_handoff"}:
            missed_ok += 1
        if label.context_transfer_ok is not None:
            ctx_checked += 1
            if r.context_transfer_ok == label.context_transfer_ok:
                ctx_correct += 1
            else:
                errors.append({"scenario": label.scenario_id, "variant": label.variant,
                               "expected": f"context_ok={label.context_transfer_ok}",
                               "predicted": f"context_ok={r.context_transfer_ok}", "rule": r.rule,
                               "reasoning": f"missing: {r.context.missing if r.context else 'no context check'}"})
    return HandoffEval(total, correct, dict(confusion), missed_ok, ctx_checked, ctx_correct, errors, cost)
