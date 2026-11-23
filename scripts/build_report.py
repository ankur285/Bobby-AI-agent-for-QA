"""Build the improvement report from saved grader results. No API calls, free to run.

Usage:
    python scripts/build_report.py
    python scripts/build_report.py --hallucination hallucination-v1 --handoff handoff-v1

Reads results/<version>.jsonl for each grader, plus the conversations, KB and escalation policy
(never the labels). Writes results/report-<hallucination-version>+<handoff-version>.md.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.graders import hallucination, handoff  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.kb import load_articles  # noqa: E402
from bobby.report import build_report, parse_policy_rules, render_markdown  # noqa: E402
from bobby.schema import Conversation  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hallucination", default=hallucination.GRADER_VERSION)
    parser.add_argument("--handoff", default=handoff.GRADER_VERSION)
    args = parser.parse_args()

    try:
        h_results = read_jsonl(config.results_path(args.hallucination), hallucination.HallucinationResult)
        ho_results = read_jsonl(config.results_path(args.handoff), handoff.HandoffResult)
    except FileNotFoundError as e:
        print(f"Missing grader results: {e}. Run the grader first.", file=sys.stderr)
        return 1

    report = build_report(
        h_results,
        ho_results,
        read_jsonl(config.CONVERSATIONS_PATH, Conversation),
        load_articles(config.KB_DIR),
        parse_policy_rules(config.POLICY_PATH.read_text(encoding="utf-8")),
    )
    out = config.RESULTS_DIR / f"report-{args.hallucination}+{args.handoff}.md"
    out.write_text(render_markdown(report), encoding="utf-8", newline="\n")

    print(f"Wrote {out.relative_to(config.ROOT)}")
    print(f"{report.conversations_with_issues}/{report.conversations_graded} conversations have a material issue; "
          f"{len(report.groups)} issue groups.")
    for i, g in enumerate(report.groups[: config.REPORT_TOP_N], start=1):
        print(f"  {i}. {g.issue_type:<20} {g.topic_title[:45]:<46} {len(g.conversation_ids)} conv  -> {g.owner}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
