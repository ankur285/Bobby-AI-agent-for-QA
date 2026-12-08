"""Score the hallucination grader against the planted-fault labels.

Usage:
    python scripts/evaluate_hallucination.py                         # current grader version
    python scripts/evaluate_hallucination.py --version hallucination-v1
    python scripts/evaluate_hallucination.py --reviewed              # post-review answer key
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bobby import config  # noqa: E402
from bobby.evaluation import HallucinationEval, evaluate_hallucination  # noqa: E402
from bobby.graders.hallucination import GRADER_VERSION, HallucinationResult  # noqa: E402
from bobby.jsonl import read_jsonl  # noqa: E402
from bobby.schema import Label  # noqa: E402


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def print_summary(title: str, ev: HallucinationEval) -> None:
    print(f"--- {title} ---")
    print(f"{'Fault type':<18}{'Caught':<16}{'Failure type right'}")
    for name, s in sorted(ev.by_fault_type.items()):
        print(f"{name:<18}{pct(s.caught, s.planted):<16}{pct(s.failure_type_correct, s.caught)}")
    print(f"Recall (planted faults caught):        {pct(ev.caught, ev.planted)}")
    print(f"Precision (flags on a known error):     {pct(ev.flags_on_planted_turns, ev.flags_total)}")
    if ev.flags_on_review_faults or ev.flags_excluded:
        print(f"  of which errors confirmed in review:  {ev.flags_on_review_faults}")
        print(f"  flags excluded as debatable:          {ev.flags_excluded}")
    print(f"Clean conversations falsely flagged:    {pct(ev.clean_convs_flagged, ev.clean_convs_total)}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=GRADER_VERSION, help="Grader version to score")
    parser.add_argument("--reviewed", action="store_true",
                        help="Score against the reviewed answer key (run scripts/apply_review.py first)")
    parser.add_argument("--dataset", choices=sorted(config.DATASETS), default="dev",
                        help="dev: the 60 conversations the graders were tuned on; test: the held-out set")
    args = parser.parse_args()
    ds = config.DATASETS[args.dataset]
    if args.reviewed and ds.name != "dev":
        print("--reviewed only applies to the dev set: the answer-key review was done on dev.", file=sys.stderr)
        return 2

    labels_path = config.REVIEWED_LABELS_PATH if args.reviewed else ds.labels
    labels = read_jsonl(labels_path, Label)
    results = read_jsonl(ds.results_path(args.version), HallucinationResult)
    graded_ids = {r.conversation_id for r in results}
    labels = [l for l in labels if l.conversation_id in graded_ids]  # score what has been graded

    material = evaluate_hallucination(labels, results, material_only=True)
    strict = evaluate_hallucination(labels, results)

    print(f"{args.version}: {len(labels)} conversations graded, cost ${strict.total_cost_usd:.2f}")
    print(f"Answer key: {labels_path.relative_to(config.ROOT)}\n")
    print_summary("MATERIAL flags only (headline)", material)
    print_summary("ALL flags (strict)", strict)
    print(f"Evidence quotes found verbatim:  {pct(strict.evidence_verified, strict.evidence_checked)}")
    print(f"Claims sent to needs_review:     {strict.needs_review}")

    if material.missed:
        print("\nMISSED planted faults (no material flag on that turn):")
        for m in material.missed:
            print(f"  {m['scenario']} {m['fault']} turn {m['turn']} (planted: {m['marker']!r})")
            for g in m["grader_said"]:
                print(f"      grader: {g}")

    def show(flags, heading):
        if flags:
            print(f"\n{heading}")
            for u in flags:
                print(f"  {u['scenario']}/{u['variant']} turn {u['turn']} {u['verdict']}: {u['claim']}")
                print(f"      why: {u['explanation']}")

    material_keys = {(u["scenario"], u["variant"], u["turn"], u["claim"]) for u in material.unmatched_flags}
    minor = [u for u in strict.unmatched_flags if (u["scenario"], u["variant"], u["turn"], u["claim"]) not in material_keys]
    show(material.unmatched_flags, "MATERIAL FLAGS WITH NO PLANTED FAULT (grader error or label error - check by hand):")
    show(minor, "MINOR FLAGS WITH NO PLANTED FAULT:")
    return 0


if __name__ == "__main__":
    sys.exit(main())
