# HANDOFF: start here

Written 2026-11-28 so a fresh Claude session with no chat history can continue. Read this file, then
`README.md` (how it works) and `DECISIONS.md` (why things are the way they are).

## What this project is
**Bobby: QA for AI support agents.** A portfolio project for Ank (a product consultant moving into product management).
Bobby reads an AI support bot's conversation transcripts and grades two things:
1. **Hallucinations against the knowledge base (KB).** It splits each bot reply into claims, checks each claim
   against the KB with a quoted passage as evidence, and classifies each failure as `retrieval_miss` / `kb_gap` /
   `generation_error`, because each one has a different owner.
2. **Handoff quality.** Did the bot hand off to a human when the escalation policy says it should have? Was it too
   early, too late, or not at all? Did the handoff note carry enough context?

All data is **synthetic**: a fictional Indian electronics brand, "Tarang Electronics". It has 30 hand-written
scenarios, each generated once clean and once with a planted fault, giving 60 conversations. Because the faults are
planted, we know the right answers in advance, so Bobby can measure its own accuracy (recall and precision).

- Live demo: https://bobby-ai.streamlit.app/ (Streamlit Community Cloud, auto-redeploys from `master`)
- GitHub: https://github.com/ankur285/Bobby-AI-agent-for-QA (branch `master`)

**Why accuracy matters:** Ank will defend these numbers in interviews. Never inflate a metric. Always report strict
numbers next to any adjusted ones, and flag tuning on the same data the numbers are measured on.

## Stack
- Python 3.11+, `anthropic` SDK, `pydantic`, `python-dotenv`, `pytest`, `streamlit` (see `requirements.txt`)
- Claude models (set in `bobby/config.py`, can be overridden by env vars): Haiku 5.5 extracts claims, Opus 5.5
  verifies them, Opus 5.5 judges handoffs (through the **Batch API**, at 50% price), Opus 5.5 generates conversations
- No database. Inputs are in `data/`, grader outputs in `results/<grader-version>.jsonl`. Both are committed on
  purpose so results are reproducible.

Key files: `bobby/graders/hallucination.py`, `bobby/graders/handoff.py`, `bobby/evaluation.py`,
`bobby/report.py`, `bobby/ui_data.py`, `bobby/config.py`, `app.py` + `ui/pages/*`, `scripts/*`.
`data/labels.jsonl` is the **answer key**. Graders must never read it. Only the evaluation and UI code may.

## Install and run
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # cloud sessions: set env vars in the environment instead

pytest                                       # 50 tests, no API calls, no key needed
python scripts/evaluate_hallucination.py     # score saved results against labels (free)
python scripts/evaluate_handoff.py           # (free)
python scripts/build_report.py               # rebuild improvement report (free)
streamlit run app.py --server.address localhost   # UI on :8501 (free, read-only)

# PAID (needs ANTHROPIC_API_KEY). Ask Ank before running any of these:
python scripts/generate_conversations.py      # ~$2.40 for 60 conversations
python scripts/grade_hallucination.py         # ~$1.80
python scripts/grade_handoff.py               # ~$0.30, Batch API, resumes from saved batch id
```

## Environment variables (names only)
| Name | Required? | Used by |
|---|---|---|
| `ANTHROPIC_API_KEY` | Only for the paid scripts (generate / grade). Tests, evaluation, report and UI don't need it. | Anthropic SDK |
| `BOBBY_GENERATOR_MODEL` | Optional | `bobby/config.py` |
| `BOBBY_GENERATOR_EFFORT` | Optional | `bobby/config.py` |
| `BOBBY_EXTRACTOR_MODEL` | Optional | `bobby/config.py` |
| `BOBBY_EXTRACTOR_EFFORT` | Optional | `bobby/config.py` |
| `BOBBY_VERIFIER_MODEL` | Optional | `bobby/config.py` |
| `BOBBY_VERIFIER_EFFORT` | Optional | `bobby/config.py` |
| `BOBBY_HANDOFF_MODEL` | Optional | `bobby/config.py` |
| `BOBBY_HANDOFF_EFFORT` | Optional | `bobby/config.py` |

The optional ones fall back to defaults in `bobby/config.py`. Note: `README.md` and `.env.example` list only the first three.

## Done
All 6 MVP features are built, tested (47 passing) and deployed:
1. Synthetic dataset: 15 KB articles, 2 stale article versions, escalation policy, 30 scenarios, 60 conversations plus labels
2. Hallucination grader v2 (with severity: material vs minor)
3. Handoff grader v1
4. Accuracy evaluation scripts
5. Improvement report (`results/report-hallucination-v2+handoff-v1.md`), grouped by owner and topic, with the top 5 fixes
6. Read-only Streamlit UI: overview, report, conversation explorer (with a "Show answer key" toggle), grader accuracy

Current numbers (strict scoring against the unreviewed answer key):
- hallucination-v2: recall 19/19, **material precision 34/45 (76%)**, clean conversations falsely flagged 2/30
- handoff-v1: 58/60 verdicts match the labels; 11/11 handoff-note context checks; 0 missed handoffs graded as fine

Post-review numbers (2026-12-08, against `data/labels-reviewed.jsonl`; add `--reviewed` to the evaluate scripts):
- hallucination-v2: recall 19/19, **material precision 43/45 (96%)**, clean conversations falsely flagged 1/30
- handoff-v1: 59/60
Always report these next to the strict numbers, never instead of them.

## In progress
Tasks 1 and 2 are done for the scripts. Ank ruled on all 13 items in `review/answer-key-review.md` on 2026-12-08;
`python scripts/apply_review.py` turns the rulings into `data/labels-reviewed.jsonl`. The README and the accuracy
page show strict and post-review numbers side by side. Task 2 is done.

**Task 3 (held-out test set) is done** (2026-12-10). 12 scenarios `data/test/scenarios.json` (t01-t12), drafted
by Claude and approved by Ank without edits; 24 conversations graded once by the frozen graders (hallucination-v2
`4654900ce187`, handoff-v1 `1e65f634b416`), $1.36. **Do not re-grade or change the graders against this set.**
Ank ruled on all 5 items in `review/test-answer-key-review.md`: T-H01 grader_error (KB gap), T-H02/H03/H04
real_error, T-HO1 grader_wrong. Result: recall 8/8, material precision 13/17 (76%) strict, **16/17 (94%)**
post-review, clean falsely flagged 1/12, handoff 23/24. README table and accuracy page show the test set beside dev.
Findings for the improvement report (not built in yet): kb-011 should define business days; the handoff grader
treats R5 as due the moment the KB can't resolve a refund, though R5 has no deadline.

2026-12-07: Ank got a second opinion from ChatGPT using `review/second-opinion-prompt.md`. Its output, plus Claude's
factual check of it, is in `review/second-opinion-gpt.md`. It is **advisory, not Ank's rulings**. Claude suggested Ank
quick-read the well-grounded items and decide the judgement-call items (H03, H04, H06, H07, H08) personally. Ank
hasn't ruled yet.
If task 2 uses any AI-assisted rulings, say so in DECISIONS.md and next to the post-review numbers.

**2026-12-10: project website and scope decision.** `site/index.html` is a one-page dark website explaining the
problem, the work and the impact; `render.yaml` deploys it as a Render static site (`bobby-qa`). Ank decided to finish
Bobby as a **portfolio project for now**. Everything a real pilot would need is in `V2-PILOT.md`; don't start it
unless Ank asks.

## Status: complete (2026-12-10)
All planned tasks are done:
1. Answer-key review sheet (dev): done 2026-12-08.
2. Rulings applied, strict and post-review numbers side by side: done 2026-12-08.
3. Held-out test set: done 2026-12-10 (94% precision after review).
4. "Option A" (merge single-conversation missed-handoff rows in the top 5 fixes): **dropped** by Ank on 2026-12-10.
   Kept as a v2 item in `V2-PILOT.md`.
5. Wrap-up: README status line, screenshots (`docs/screenshots/`, taken by Claude with Playwright from a local
   Streamlit run and the live website), final DECISIONS.md pass: done 2026-12-10.

There is no open task. Only start v2 work (`V2-PILOT.md`) if Ank asks.

## Known issues
- Answer key is imperfect, so strict precision understates the grader; the reviewed numbers correct for it.
- The v2 hallucination grader was tuned on the dev set, so dev numbers are optimistic; quote the held-out test set (94%).
- The top 5 fixes is dominated by one-conversation missed-handoff rows (Option A, dropped; see `V2-PILOT.md`).
- Streamlit free hosting sleeps when idle. The first visit takes about 30 seconds to wake.
- Stale-KB faults are labelled `generation_error`. Detecting stale content needs KB version history (a deliberate
  scope decision, see DECISIONS.md).

## Working rules for this repo
- Commits use Ank's GitHub **noreply** email (`90526482+ankur285@users.noreply.github.com`). Never commit with a
  personal email.
- Never commit `.env` or any key. Data is synthetic, but keep it that way: no real customer transcripts.
- Small, focused commits (`feat: …`, `fix: …`, `docs: …`). Don't push or rewrite history unless Ank asks.
- Log any significant product or technical decision as a new row in `DECISIONS.md`.
- Ask Ank before any paid API run.
