"""Run the handoff grader over the conversation dataset using the Batch API (50% price).

Usage:
    python scripts/grade_handoff.py             # all ungraded conversations
    python scripts/grade_handoff.py --limit 4   # small test batch

Reads data/conversations.jsonl only (never the labels). Writes results/<grader-version>.jsonl.
Batches usually finish in minutes. If the script is interrupted, run it again: it resumes the
same batch instead of paying for a new one.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from bobby import config  # noqa: E402
from bobby.batch import build_params, collect, submit_or_resume, wait_for  # noqa: E402
from bobby.graders.handoff import (  # noqa: E402
    GRADER_VERSION,
    HandoffJudgement,
    HandoffResult,
    build_result,
    compute_signals,
    judge_system_prompt,
    judge_user_prompt,
    prompt_hash,
)
from bobby.jsonl import append_jsonl, read_jsonl  # noqa: E402
from bobby.kb import load_articles  # noqa: E402
from bobby.schema import Conversation  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, help="Grade at most N conversations")
    parser.add_argument("--dataset", choices=sorted(config.DATASETS), default="dev",
                        help="dev: the 60 conversations the graders were tuned on; test: the held-out set")
    args = parser.parse_args()

    ds = config.DATASETS[args.dataset]
    ds.results_dir.mkdir(parents=True, exist_ok=True)
    out = ds.results_path(GRADER_VERSION)
    state = ds.results_dir / f".{GRADER_VERSION}.pending.json"
    current = prompt_hash()

    conversations = read_jsonl(ds.conversations, Conversation)
    done = set()
    if out.exists():
        done = {r.conversation_id for r in read_jsonl(out, HandoffResult) if r.prompt_hash == current}
    todo = [c for c in conversations if c.conversation_id not in done]
    if args.limit:
        todo = todo[: args.limit]
    if not todo and not state.exists():
        print("Nothing to grade.")
        return 0

    system = judge_system_prompt(config.POLICY_PATH.read_text(encoding="utf-8"), load_articles(config.KB_DIR))
    by_id = {c.conversation_id: c for c in conversations}
    signals = {c.conversation_id: compute_signals(c) for c in conversations}
    requests = {
        c.conversation_id: build_params(
            model=config.HANDOFF_MODEL,
            effort=config.HANDOFF_EFFORT,
            system=system,
            user=judge_user_prompt(c, signals[c.conversation_id]),
            output_format=HandoffJudgement,
        )
        for c in todo
    }

    client = anthropic.Anthropic()
    try:
        batch_id = submit_or_resume(client, state, requests)
        wait_for(client, batch_id)
        items = collect(client, batch_id, HandoffJudgement, config.HANDOFF_MODEL)
    except anthropic.APIError as e:
        print(f"API error: {e}", file=sys.stderr)
        return 1

    cost, failures = 0.0, []
    for item in items:
        cost += item.usage.cost_usd()
        conv = by_id.get(item.custom_id)
        if item.parsed is None or conv is None:
            failures.append(f"{item.custom_id}: {item.error or 'unknown conversation'}")
            continue
        result = build_result(conv, signals[conv.conversation_id], item.parsed, item.usage.cost_usd())
        append_jsonl(out, result)
        print(f"  {result.conversation_id}: {result.verdict} ({result.rule}), context ok={result.context_transfer_ok}")

    state.unlink()  # batch fully collected; the next run starts a new one
    print(f"\nDone: {len(items) - len(failures)} graded, {len(failures)} failed. Approx. cost ${cost:.2f} (batch price)")
    for f in failures:
        print("  FAILED " + f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
