"""Generate the synthetic conversation dataset.

Usage:
    python scripts/generate_conversations.py --dry-run          # print one prompt, no API calls
    python scripts/generate_conversations.py --only s01,s20     # small paid test run
    python scripts/generate_conversations.py                    # full dataset

Writes data/conversations.jsonl (what graders see) and data/labels.jsonl (the answer key).
Re-running skips conversations that already exist, so an interrupted run can be resumed.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from bobby import config  # noqa: E402
from bobby.generation import (  # noqa: E402
    GenerationError,
    build_system_prompt,
    build_user_prompt,
    conversation_id,
    generate_one,
    load_scenarios,
)
from bobby.kb import kb_as_prompt, load_articles  # noqa: E402
from bobby.llm import Usage  # noqa: E402


def existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8") as f:
        return {json.loads(line)["conversation_id"] for line in f if line.strip()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="Comma-separated scenario ids, e.g. s01,s20")
    parser.add_argument("--workers", type=int, default=4, help="Parallel API calls (default 4)")
    parser.add_argument("--dry-run", action="store_true", help="Print the prompts for the first job and exit")
    parser.add_argument("--dataset", choices=sorted(config.DATASETS), default="dev",
                        help="dev: the 60 conversations the graders were tuned on; test: the held-out set")
    args = parser.parse_args()

    ds = config.DATASETS[args.dataset]
    scenarios = load_scenarios(ds.scenarios)
    if args.only:
        wanted = {s.strip() for s in args.only.split(",")}
        unknown = wanted - {s.id for s in scenarios}
        if unknown:
            print(f"Unknown scenario ids: {sorted(unknown)}", file=sys.stderr)
            return 2
        scenarios = [s for s in scenarios if s.id in wanted]

    system_prompt = build_system_prompt(
        kb_as_prompt(load_articles(config.KB_DIR)),
        config.POLICY_PATH.read_text(encoding="utf-8"),
    )

    done = existing_ids(ds.labels)
    jobs = [
        (s, v)
        for s in scenarios
        for v in ("clean", "faulty")
        if conversation_id(s.id, v) not in done
    ]

    if args.dry_run:
        if not jobs:
            print("Nothing to generate.")
            return 0
        s, v = jobs[0]
        print("=== SYSTEM ===\n" + system_prompt + "\n\n=== USER ===\n" + build_user_prompt(s, v))
        print(f"\n{len(jobs)} conversation(s) would be generated with {config.GENERATOR_MODEL}.")
        return 0

    if not jobs:
        print("Nothing to generate: all requested conversations already exist.")
        return 0

    print(f"[{ds.name}] Generating {len(jobs)} conversation(s) with {config.GENERATOR_MODEL} (effort {config.GENERATOR_EFFORT})...")
    client = anthropic.Anthropic()
    total = Usage()
    failures = []

    with (
        ThreadPoolExecutor(max_workers=args.workers) as pool,
        ds.conversations.open("a", encoding="utf-8") as conv_file,
        ds.labels.open("a", encoding="utf-8") as label_file,
    ):
        futures = {pool.submit(generate_one, client, system_prompt, s, v): (s, v) for s, v in jobs}
        for future in as_completed(futures):
            s, v = futures[future]
            try:
                conv, label, usage, attempts = future.result()
            except anthropic.AuthenticationError:
                print("Authentication failed: check ANTHROPIC_API_KEY in .env", file=sys.stderr)
                pool.shutdown(cancel_futures=True)
                return 1
            except (GenerationError, anthropic.APIError) as e:
                failures.append(f"{s.id}/{v}: {e}")
                print(f"  FAILED {s.id}/{v}: {e}")
                continue
            # Write the conversation and its label together so the two files stay in sync.
            conv_file.write(conv.model_dump_json() + "\n")
            label_file.write(label.model_dump_json() + "\n")
            conv_file.flush()
            label_file.flush()
            total.add(usage)
            retry_note = f" ({attempts} attempts)" if attempts > 1 else ""
            print(f"  ok {s.id}/{v} -> {conv.conversation_id}{retry_note}")

    generated = len(jobs) - len(failures)
    print(
        f"\nDone: {generated} generated, {len(failures)} failed.\n"
        f"Tokens: {total.input_tokens:,} in, {total.output_tokens:,} out, "
        f"{total.cache_read_tokens:,} cache read, {total.cache_write_tokens:,} cache write.\n"
        f"Approx. cost of successful conversations: ${total.cost_usd():.2f}"
    )
    if failures:
        print("Failures (re-run the script to retry them):")
        for f in failures:
            print("  " + f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
