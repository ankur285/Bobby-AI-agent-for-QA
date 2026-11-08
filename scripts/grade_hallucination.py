"""Run the hallucination grader over the conversation dataset.

Usage:
    python scripts/grade_hallucination.py --limit 4      # small paid test run
    python scripts/grade_hallucination.py                # all conversations

Reads data/conversations.jsonl only (never the labels). Writes results/hallucination.jsonl.
Re-running skips conversations already graded with the current prompt version.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from bobby import config  # noqa: E402
from bobby.graders.hallucination import HallucinationGrader, HallucinationResult, prompt_hash  # noqa: E402
from bobby.jsonl import append_jsonl, read_jsonl  # noqa: E402
from bobby.kb import load_articles  # noqa: E402
from bobby.llm import LLMError  # noqa: E402
from bobby.schema import Conversation  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, help="Grade at most N conversations")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    conversations = read_jsonl(config.CONVERSATIONS_PATH, Conversation)
    out = config.HALLUCINATION_RESULTS_PATH
    current = prompt_hash()
    done = set()
    if out.exists():
        done = {r.conversation_id for r in read_jsonl(out, HallucinationResult) if r.prompt_hash == current}
    todo = [c for c in conversations if c.conversation_id not in done]
    if args.limit:
        todo = todo[: args.limit]
    if not todo:
        print("Nothing to grade.")
        return 0

    print(f"Grading {len(todo)} conversation(s): extract with {config.EXTRACTOR_MODEL}, "
          f"verify with {config.VERIFIER_MODEL} (effort {config.VERIFIER_EFFORT})...")
    grader = HallucinationGrader(anthropic.Anthropic(), load_articles(config.KB_DIR))
    failures, cost = [], 0.0

    def record(result: HallucinationResult) -> None:
        nonlocal cost
        append_jsonl(out, result)
        cost += result.cost_usd
        flagged = sum(c.verdict in {"contradicted", "unsupported"} for c in result.claims)
        print(f"  ok {result.conversation_id}: {len(result.claims)} claims, {flagged} flagged, ${result.cost_usd:.3f}")

    try:
        # Grade the first conversation alone so the KB prompt is cached before the parallel calls start.
        record(grader.grade(todo[0]))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(grader.grade, c): c for c in todo[1:]}
            for future in as_completed(futures):
                conv = futures[future]
                try:
                    record(future.result())
                except (LLMError, anthropic.APIError) as e:
                    if isinstance(e, anthropic.AuthenticationError):
                        raise
                    failures.append(conv.conversation_id)
                    print(f"  FAILED {conv.conversation_id}: {e}")
    except anthropic.AuthenticationError:
        print("Authentication failed: check ANTHROPIC_API_KEY in .env", file=sys.stderr)
        return 1

    print(f"\nDone: {len(todo) - len(failures)} graded, {len(failures)} failed. Approx. cost ${cost:.2f}")
    if failures:
        print("Re-run the script to retry failures.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
