"""Apply Ank's rulings from the review sheet to build the reviewed answer key. No API calls, free to run.

Usage:
    python scripts/apply_review.py      # reads review/answer-key-review.md, writes data/labels-reviewed.jsonl

data/labels.jsonl is never modified, so strict and post-review numbers can be reported side by side.
Score against the result with: python scripts/evaluate_hallucination.py --reviewed (and evaluate_handoff.py).
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.graders import hallucination, handoff  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.review import apply_rulings, parse_rulings  # noqa: E402
from bobby.schema import Label  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hallucination", default=hallucination.GRADER_VERSION)
    parser.add_argument("--handoff", default=handoff.GRADER_VERSION)
    args = parser.parse_args()

    try:
        rulings = parse_rulings(config.REVIEW_SHEET_PATH.read_text(encoding="utf-8"))
        reviewed = apply_rulings(
            read_jsonl(config.LABELS_PATH, Label),
            read_jsonl(config.results_path(args.hallucination), hallucination.HallucinationResult),
            read_jsonl(config.results_path(args.handoff), handoff.HandoffResult),
            rulings,
        )
    except (ValueError, FileNotFoundError) as e:
        print(f"Not applied: {e}", file=sys.stderr)
        return 1

    with config.REVIEWED_LABELS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for label in reviewed:
            f.write(label.model_dump_json() + "\n")

    counts = Counter(r.ruling for r in rulings)
    print(f"Applied {len(rulings)} rulings: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f"Wrote {config.REVIEWED_LABELS_PATH.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
