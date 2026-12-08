"""Run the hallucination grader over the conversation dataset.

Usage:
    python scripts/grade_hallucination.py --limit 4      # small paid test run
    python scripts/grade_hallucination.py                # all conversations

Reads data/conversations.jsonl only (never the labels). Writes results/<grader-version>.jsonl.
Re-running skips conversations already graded with the current prompt version.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from bobby import config  # noqa: E402
from bobby.graders.hallucination import (  # noqa: E402
    GRADER_VERSION,
    HallucinationGrader,
    HallucinationResult,
    prompt_hash,
)
from bobby.jsonl import append_jsonl, read_jsonl  # noqa: E402
from bobby.kb import load_articles  # noqa: E402
from bobby.llm import LLMError  # noqa: E402
from bobby.schema import Conversation  # noqa: E402


def is_fatal(e: Exception) -> bool:
    """Errors that would repeat on every call (bad key, no credits), so the run should stop."""
    if isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return True
    return isinstance(e, anthropic.BadRequestError) and "credit balance" in str(e).lower()


def fatal_message(e: Exception) -> str:
    if isinstance(e, anthropic.AuthenticationError):
        return "authentication failed - check ANTHROPIC_API_KEY in .env"
    if isinstance(e, anthropic.BadRequestError) and "credit balance" in str(e).lower():
        return "Anthropic account is out of credits - add credits under Plans & Billing in the Console"
    return str(e)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, help="Grade at most N conversations")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--dataset", choices=sorted(config.DATASETS), default="dev",
                        help="dev: the 60 conversations the graders were tuned on; test: the held-out set")
    args = parser.parse_args()

    ds = config.DATASETS[args.dataset]
    conversations = read_jsonl(ds.conversations, Conversation)
    out = ds.results_path(GRADER_VERSION)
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

    print(f"[{ds.name}] Grading {len(todo)} conversation(s): extract with {config.EXTRACTOR_MODEL}, "
          f"verify with {config.VERIFIER_MODEL} (effort {config.VERIFIER_EFFORT})...")
    grader = HallucinationGrader(
        anthropic.Anthropic(),
        load_articles(config.KB_DIR),
        config.POLICY_PATH.read_text(encoding="utf-8"),
    )
    failures, cost = [], 0.0

    def record(result: HallucinationResult) -> None:
        nonlocal cost
        append_jsonl(out, result)
        cost += result.cost_usd
        flagged = [c for c in result.claims if c.verdict in {"contradicted", "unsupported"}]
        material = sum(c.severity == "material" for c in flagged)
        print(f"  ok {result.conversation_id}: {len(result.claims)} claims, "
              f"{material} material + {len(flagged) - material} minor flags, ${result.cost_usd:.3f}")

    try:
        # Grade the first conversation alone so the KB prompt is cached before the parallel calls start.
        # If it fails, stop: the same problem would hit every other call.
        record(grader.grade(todo[0]))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(grader.grade, c): c for c in todo[1:]}
            for future in as_completed(futures):
                conv = futures[future]
                try:
                    record(future.result())
                except (LLMError, anthropic.APIError) as e:
                    if is_fatal(e):
                        pool.shutdown(cancel_futures=True)
                        raise
                    failures.append(conv.conversation_id)
                    print(f"  FAILED {conv.conversation_id}: {e}")
    except (LLMError, anthropic.APIError) as e:
        print(f"\nStopped: {fatal_message(e)}", file=sys.stderr)
        print(f"Graded before stopping are saved; re-run to continue. Cost so far ${cost:.2f}", file=sys.stderr)
        return 1

    print(f"\nDone: {len(todo) - len(failures)} graded, {len(failures)} failed. Approx. cost ${cost:.2f}")
    if failures:
        print("Re-run the script to retry failures.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
