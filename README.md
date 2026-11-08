# Bobby — QA for AI Agents

> Status: MVP in progress. Synthetic data only.

## What it does
Bobby reads an AI support agent's conversations and finds where the agent is failing and who should fix it. It grades two things that human-QA scorecards miss:

- **Hallucinations against the knowledge base (KB):** splits each bot reply into factual claims, checks each claim against the KB, and quotes the passage as evidence. Failures are classified as *retrieval miss*, *KB gap* or *generation error*, because each one has a different fix and owner.
- **Handoff quality:** judges whether the bot escalated to a human when it should have, too early, too late or not at all, against a plain-language escalation policy. It also checks whether the handoff note passed enough context.

Bobby also measures its own accuracy. Synthetic conversations have planted faults with known labels, so grader recall and precision can be measured.

## Why it exists
B2B teams run many AI agents but can't tell how well they perform or where they fall short. Vendor analytics measure volume (containment, deflection), not correctness. Human-QA tools grade tone and empathy, but AI agents usually fail by stating false facts with confidence or by getting the handoff wrong.

## MVP scope
1. Synthetic dataset: a fictional Indian electronics brand ("Tarang Electronics"), with a KB, an escalation policy and conversations with planted faults.
2. Hallucination grader.
3. Handoff grader.
4. Grader-accuracy evaluation script.
5. Improvement report grouped by failure type and owner.
6. Streamlit UI.

Phase 2: regression testing (replay a golden set against a changed prompt or KB and diff the results).

## Project layout
```
data/
  kb/                  Current KB articles (Markdown + frontmatter)
  kb_stale/            Outdated article versions, used only to plant "stale article" faults
  escalation_policy.md Plain-language escalation rules
  uncovered_topics.md  Topics the KB deliberately doesn't cover (for "invented policy" faults)
```

## How to run
_TBD. Python + Streamlit + Claude API._

## Environment variables
See `.env.example`. _TBD._
