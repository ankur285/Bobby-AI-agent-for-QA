"""Score the hallucination grader against the planted-fault labels.

Usage:
    python scripts/evaluate_hallucination.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.evaluation import evaluate_hallucination  # noqa: E402
from bobby.graders.hallucination import HallucinationResult  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.schema import Label  # noqa: E402


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def main() -> int:
    labels = read_jsonl(config.LABELS_PATH, Label)
    results = read_jsonl(config.HALLUCINATION_RESULTS_PATH, HallucinationResult)
    graded_ids = {r.conversation_id for r in results}
    labels = [l for l in labels if l.conversation_id in graded_ids]  # score what has been graded
    ev = evaluate_hallucination(labels, results)

    print(f"Graded conversations: {len(labels)}   cost: ${ev.total_cost_usd:.2f}\n")
    print(f"{'Fault type':<18}{'Caught':<16}{'Failure type right'}")
    for name, s in sorted(ev.by_fault_type.items()):
        print(f"{name:<18}{pct(s.caught, s.planted):<16}{pct(s.failure_type_correct, s.caught)}")
    print(f"\nRecall (planted faults caught):        {pct(ev.caught, ev.planted)}")
    print(f"Precision (flags on a planted fault):   {pct(ev.flags_on_planted_turns, ev.flags_total)}")
    print(f"Clean conversations with any flag:      {pct(ev.clean_convs_flagged, ev.clean_convs_total)}")
    print(f"Evidence quotes found verbatim in KB:   {pct(ev.evidence_verified, ev.evidence_checked)}")
    print(f"Claims sent to needs_review:            {ev.needs_review}")

    if ev.missed:
        print("\nMISSED planted faults:")
        for m in ev.missed:
            print(f"  {m['scenario']} {m['fault']} turn {m['turn']} (planted: {m['marker']!r})")
            for g in m["grader_said"]:
                print(f"      grader: {g}")
    if ev.unmatched_flags:
        print("\nFLAGS WITH NO PLANTED FAULT (grader error or label error - check by hand):")
        for u in ev.unmatched_flags:
            print(f"  {u['scenario']}/{u['variant']} turn {u['turn']} {u['verdict']}: {u['claim']}")
            print(f"      why: {u['explanation']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
