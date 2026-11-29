"""Build the answer-key review sheet from saved grader results. No API calls, free to run.

Usage:
    python scripts/build_review_sheet.py            # writes review/answer-key-review.md
    python scripts/build_review_sheet.py --force    # overwrite an existing sheet (DISCARDS any rulings in it)

Lists every grader/answer-key disagreement with its evidence and a blank ruling for Ank to fill in.
Reads the labels on purpose: this is review tooling, like the evaluation scripts, not a grader.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.graders import hallucination, handoff  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.report import parse_policy_rules  # noqa: E402
from bobby.review import find_handoff_disputes, find_hallucination_disputes, render_review_sheet  # noqa: E402
from bobby.schema import Conversation, Label  # noqa: E402

OUT_PATH = config.ROOT / "review" / "answer-key-review.md"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hallucination", default=hallucination.GRADER_VERSION)
    parser.add_argument("--handoff", default=handoff.GRADER_VERSION)
    parser.add_argument("--force", action="store_true", help="Overwrite an existing sheet, discarding its rulings")
    args = parser.parse_args()

    if OUT_PATH.exists() and not args.force:
        print(f"{OUT_PATH.relative_to(config.ROOT)} already exists and may hold rulings. "
              "Use --force to overwrite it.", file=sys.stderr)
        return 1

    labels = read_jsonl(config.LABELS_PATH, Label)
    conversations = read_jsonl(config.CONVERSATIONS_PATH, Conversation)
    h_items = find_hallucination_disputes(
        labels, conversations,
        read_jsonl(config.results_path(args.hallucination), hallucination.HallucinationResult))
    ho_items = find_handoff_disputes(
        labels, conversations, read_jsonl(config.results_path(args.handoff), handoff.HandoffResult))
    kb_files = {path.name.split("-", 2)[0] + "-" + path.name.split("-", 2)[1]: path.name
                for path in sorted(config.KB_DIR.glob("kb-*.md"))}
    rules = parse_policy_rules(config.POLICY_PATH.read_text(encoding="utf-8"))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_review_sheet(args.hallucination, args.handoff, h_items, ho_items, rules, kb_files),
                        encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_PATH.relative_to(config.ROOT)}: {len(h_items)} hallucination flags, "
          f"{len(ho_items)} handoff verdicts to review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
