"""Score the handoff grader against the planted labels.

Usage:
    python scripts/evaluate_handoff.py
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.evaluation import HANDOFF_VERDICTS, evaluate_handoff  # noqa: E402
from bobby.graders.handoff import GRADER_VERSION, HandoffResult  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.schema import Label  # noqa: E402

SHORT = {"correct_handoff": "ok_hand", "correct_no_handoff": "ok_none", "missed_handoff": "missed",
         "unnecessary_handoff": "unneeded", "late_handoff": "late"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=GRADER_VERSION)
    args = parser.parse_args()

    labels = read_jsonl(config.LABELS_PATH, Label)
    results = read_jsonl(config.results_path(args.version), HandoffResult)
    ev = evaluate_handoff(labels, results)

    print(f"{args.version}: {ev.total} conversations, cost ${ev.total_cost_usd:.2f}\n")
    print(f"Verdict accuracy:                    {ev.correct}/{ev.total} ({100 * ev.accuracy:.0f}%)")
    print(f"Missed handoffs graded as fine:      {ev.missed_scored_correct}  (costliest error)")
    print(f"Context transfer correct:            {ev.context_correct}/{ev.context_checked}\n")

    print("Confusion matrix (rows = expected, columns = grader):")
    print(" " * 11 + "".join(f"{SHORT[v]:>10}" for v in HANDOFF_VERDICTS))
    for exp in HANDOFF_VERDICTS:
        row = [ev.confusion.get((exp, pred), 0) for pred in HANDOFF_VERDICTS]
        if any(row):
            print(f"{SHORT[exp]:<11}" + "".join(f"{n:>10}" for n in row))

    if ev.errors:
        print("\nDISAGREEMENTS (grader error or label error - check by hand):")
        for e in ev.errors:
            print(f"  {e['scenario']}/{e['variant']}: expected {e['expected']}, grader {e['predicted']} ({e['rule']})")
            print(f"      {e['reasoning']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
