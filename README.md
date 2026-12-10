# Bobby — QA for AI Agents

> Status: **complete** as a portfolio project (December 2026). Synthetic data only. Held-out test set: 8/8 planted hallucinations caught, 94% precision after review, 23/24 handoff verdicts correct.
>
> **Live demo:** https://bobby-ai.streamlit.app/ (free hosting sleeps when idle; if you see a wake-up button, click it and wait ~30 seconds)
>
> **Project website:** https://bobby-qa.onrender.com/ (the problem, how it works, results and impact on one page; source in `site/`)
>
> **Next step:** this is finished as a portfolio project. What a real customer pilot would need is in [`V2-PILOT.md`](V2-PILOT.md).

## What it does
Bobby reads an AI support agent's conversations and finds where the agent is failing and who should fix it. It grades two things that human-QA scorecards miss:

- **Hallucinations against the knowledge base (KB):** splits each bot reply into factual claims, checks each claim against the KB, and quotes the passage as evidence. Failures are classified as *retrieval miss*, *KB gap* or *generation error*, because each one has a different fix and owner.
- **Handoff quality:** judges whether the bot escalated to a human when it should have, too early, too late or not at all, against a plain-language escalation policy. It also checks whether the handoff note passed enough context.

Bobby also measures its own accuracy. Synthetic conversations have planted faults with known labels, so grader recall and precision can be measured.

## Why it exists
B2B teams run many AI agents but can't tell how well they perform or where they fall short. Vendor analytics measure volume (containment, deflection), not correctness. Human-QA tools grade tone and empathy, but AI agents usually fail by stating false facts with confidence or by getting the handoff wrong.

## Grader accuracy

| | Dev set, strict | Dev set, after review | **Held-out test set**, strict | **Held-out test set**, after review |
|---|---|---|---|---|
| Conversations | 60 | 60 | 24 | 24 |
| Hallucination recall (planted faults caught) | 19/19 | 19/19 | 8/8 | 8/8 |
| Hallucination precision (material flags) | 34/45 (76%) | 43/45 (96%) | 13/17 (76%) | **16/17 (94%)** |
| Clean conversations falsely flagged | 2/30 | 1/30 | 1/12 | 1/12 |
| Handoff verdicts matching the answer key | 58/60 | 59/60 | 23/24 | **23/24** |

*Strict* scores against the answer key as written before the conversations were generated. The generator made some extra mistakes nobody planted, so I reviewed every disagreement between the graders and the key by hand ([dev review](review/answer-key-review.md), [test review](review/test-answer-key-review.md)). On the dev set, 9 flags were real errors the key was missing, 2 were grader mistakes, and one handoff label was wrong. On the test set, 3 flags were real errors, 1 was a grader mistake caused by a KB gap, and the one handoff disagreement was a grader mistake. Every column can be reproduced.

The hallucination grader was tuned on the dev set, so the dev numbers are optimistic. The **held-out test set** is the honest measure: 12 new scenarios, generated after both graders were frozen and graded once, with no prompt changes afterwards. Precision held up (94% vs 96% after review).

## Screenshots

| Project website | Results section |
|---|---|
| ![Project website hero](docs/screenshots/website-hero.png) | ![Results section of the website](docs/screenshots/website-results.png) |

| Demo: overview and top 5 fixes | Demo: improvement report by owner |
|---|---|
| ![Overview page](docs/screenshots/demo-overview.png) | ![Improvement report page](docs/screenshots/demo-report.png) |

| Demo: conversation explorer with flags and evidence | Demo: grader accuracy, dev and held-out test set |
|---|---|
| ![Conversation explorer page](docs/screenshots/demo-conversations.png) | ![Grader accuracy page](docs/screenshots/demo-accuracy.png) |

## MVP scope
1. Synthetic dataset: a fictional Indian electronics brand ("Tarang Electronics"), with a KB, an escalation policy and conversations with planted faults.
2. Hallucination grader.
3. Handoff grader.
4. Grader-accuracy evaluation script.
5. Improvement report grouped by failure type and owner.
6. Streamlit UI.

Not built: regression testing (replay a golden set against a changed prompt or KB and diff the results) and everything a real customer pilot needs. Both are listed in [`V2-PILOT.md`](V2-PILOT.md).

## Project layout
```
bobby/
  schema.py            Standard conversation format (any bot's transcripts convert to this) + label format
  kb.py                Loads KB articles
  generation.py        Synthetic conversation generator with planted faults
  report.py            Improvement report: groups grader results by owner and topic
  ui_data.py           Loads saved results for the UI (no Streamlit imports, so it's testable)
app.py                 Streamlit entry point
ui/pages/              Overview, improvement report, conversation explorer, grader accuracy
scripts/
  generate_conversations.py
data/
  kb/                  Current KB articles (Markdown + frontmatter)
  kb_stale/            Outdated article versions, used only to plant "stale article" faults
  escalation_policy.md Plain-language escalation rules
  uncovered_topics.md  Topics the KB deliberately doesn't cover (for "invented policy" faults)
  scenarios.json       30 scenarios; each is generated clean and with one planted fault
  conversations.jsonl  Generated transcripts (what graders see)
  labels.jsonl         Answer key (graders never see this)
  labels-reviewed.jsonl Answer key with the review rulings applied (built by scripts/apply_review.py)
  test/                Held-out test set: 12 scenarios, 24 conversations, answer keys (same layout as above)
results/test/          Frozen graders' results on the held-out test set
review/
  answer-key-review.md      Every dev grader/answer-key disagreement, with Ank's ruling on each
  test-answer-key-review.md The same for the held-out test set
tests/
```

## How to run
Requires Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # then add your ANTHROPIC_API_KEY

pytest                                                   # tests, no API calls
python scripts/generate_conversations.py --dry-run       # show the prompt, no API calls
python scripts/generate_conversations.py --only s01,s20  # small paid test run
python scripts/generate_conversations.py                 # full dataset (60 conversations)

python scripts/grade_hallucination.py                    # grade claims against the KB (~$1.80)
python scripts/evaluate_hallucination.py                 # score it against the labels
python scripts/grade_handoff.py                          # grade handoffs via the Batch API (~$0.30)
python scripts/evaluate_handoff.py

python scripts/apply_review.py                           # turn review-sheet rulings into data/labels-reviewed.jsonl (free)
python scripts/evaluate_hallucination.py --reviewed      # score against the reviewed answer key (same for handoff)
python scripts/apply_review.py --dataset test            # same for the held-out test set (add --dataset test to
python scripts/evaluate_hallucination.py --dataset test --reviewed  # any generate/grade/evaluate script)

python scripts/build_report.py                           # improvement report from saved results (free)

streamlit run app.py --server.address localhost          # UI at http://localhost:8501 (free, no API calls)
```

Results go to `results/<grader-version>.jsonl`. The report goes to
`results/report-<hallucination-version>+<handoff-version>.md`: top fixes, then issues grouped by owner
(content team, retrieval, prompt, handoff integration, escalation policy) with quoted evidence.
Owners, fix text and priorities are set in `ISSUE_ROUTING` in `bobby/config.py`.

The UI is read-only over saved results: pick grader versions in the sidebar. The conversation explorer
shows each flag on the exact bot turn; the *Show answer key* toggle puts the planted fault next to it.
`.streamlit/config.toml` turns off Streamlit's usage statistics; `--server.address localhost` keeps a local run
off your network.

The generator resumes where it left off; delete `data/conversations.jsonl` and `data/labels.jsonl` to start over.

## Environment variables
| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Claude API key |
| `BOBBY_GENERATOR_MODEL` | No | `claude-opus-5-5` | Model that writes synthetic conversations |
| `BOBBY_GENERATOR_EFFORT` | No | `medium` | Reasoning effort for the generator (`low` is cheaper) |
