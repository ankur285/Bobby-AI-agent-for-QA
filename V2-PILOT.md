# What v2 needs before a real customer pilot

**Status (2026-12-10):** Bobby is finished as a **portfolio project** on synthetic data. This file lists the work
needed before it can be used on a real customer's transcripts. Nothing here is built yet.

Order is by priority: the items at the top block a pilot outright, the items at the bottom make it better.

## 1. Data privacy and hosting (blocks any pilot)
- **Make the GitHub repo private, or split it.** The repo is public, and the Streamlit demo reads results committed to
  it. Real transcripts or results must never be committed. Keep the public repo for the synthetic demo, and run
  customer work from a separate private deployment.
- **Remove personal details before any API call:** names, phone numbers, emails, addresses, order and card numbers.
  Replace them with placeholders that stay consistent within a conversation (`[NAME_1]`, `[ORDER_1]`) so the graders
  can still follow it. Test the redaction on Hinglish text, which off-the-shelf tools handle poorly.
- **Private deployment** with login. Streamlit Community Cloud is public, so use a private host or run it locally
  for the customer.
- **Data agreement** with the customer: what is shared, how long it's kept, who sees it, deletion at pilot end.
  Anthropic's API doesn't train on API data by default; check whether zero data retention is needed.

## 2. Getting a customer's data in
- **One transcript importer** for the customer's bot platform export (CSV or JSON), converting to `bobby/schema.py`.
  Build it for the first pilot's platform only, not every platform.
- **KB loader** for their real articles (often a help-centre export, HTML or PDF), not hand-written Markdown.
- **Escalation policy** written with the customer as plain-language rules, like `data/escalation_policy.md`.
- **Retrieval logs:** ask for them. Without them, retrieval misses and generation errors can't be told apart and land
  as "unclassified". Report that share honestly.

## 3. Proving accuracy on their data (no planted faults)
- Real conversations have no answer key, so recall can't be measured automatically.
- **Calibration sample:** a person labels 50-100 of the customer's conversations, ideally someone from their QA team.
  Reuse the review-sheet workflow (`scripts/build_review_sheet.py`, `scripts/apply_review.py`) for the disagreements.
- Report precision on their data before showing any findings. Re-check it if the KB or bot changes.
- Watch the patterns already seen: the handoff grader treats R5 (refunds over Rs 5,000) as due immediately; vague KB
  terms like "business day" cause false flags. Real KBs will have more of these.

## 4. Scale and cost
- About 4 cents per conversation with both graders (Opus 5.5 verifier). 10,000 conversations a month is about $400.
- Options: grade a sample (stratified by intent or channel), send clear-cut claims to a cheaper model, cache the KB
  part of the prompt.
- Add a spend cap and a dry-run cost estimate before each run.

## 5. Product gaps found during the portfolio build
- **Top 5 fixes:** single-conversation missed-handoff rows crowd the list ("Option A" in HANDOFF.md). With real
  volume, rank by impact (conversations affected, severity), and group similar rows.
- **Trends over time:** compare this week with last week, per owner and per issue group.
- **Regression gate (Phase 2):** replay a golden set before a prompt or KB change ships, and diff the results.
- **Stale KB content:** needs KB version history to detect; currently mislabelled as generation errors.
- **Export:** send each owner their list as CSV or a ticket (Jira, Linear), not only a page.

## 6. Pilot shape
- One design partner, one bot, one month of transcripts, 2-4 weeks.
- One success measure agreed up front, for example: "Find issues your current QA missed, at 90%+ precision on a
  labelled sample of your conversations."
- Free or low-cost in exchange for feedback and permission to describe the results (anonymised).
- Before building any of this, talk to 3-5 CX or QA leads to check that owner-routed fix lists and Indian/Hinglish
  support are a real need, since CX QA vendors and AI-eval tools are moving into grading AI agents.
