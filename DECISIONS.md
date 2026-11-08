# Decisions

Log of key product and technical decisions, with reasoning.

| Date | Decision | Why | Alternatives considered |
|------|----------|-----|-------------------------|
| 2026-11-08 | Project created as "Bobby — QA for AI agents" | — | — |
| 2026-11-08 | Analyse conversation transcripts first; simulated-customer testing later | Teams already have transcripts, so it works with any bot vendor. It answers "how is my agent doing in production?" | Active testing first: needs an integration per bot platform |
| 2026-11-08 | Grade hallucination vs KB and handoff quality; skip tone and empathy | Those are how AI agents actually fail. Tone and empathy are already covered by human-QA tools, so grading them doesn't set Bobby apart | Broad rubric (resolution, tone, efficiency): looks like existing tools |
| 2026-11-08 | Classify each hallucination as retrieval miss / KB gap / generation error | Each has a different owner and fix. This turns grades into "areas of improvement" | A single "hallucinated" flag: true but not actionable |
| 2026-11-08 | Synthetic data with planted faults | Labels are known before grading, so grader accuracy is measurable from day one. No customer data risk | Real transcripts: none available, privacy risk, no labels |
| 2026-11-08 | Code checks that every quoted KB span exists verbatim | Stops the grader from inventing its own evidence | Trust the LLM's citation |
| 2026-11-08 | Python + Streamlit + Claude API | Simple, standard in evals work, fast to demo. Grader logic kept separate from UI | Next.js + Supabase + job queue (from the original PRD): too much infra for a portfolio MVP |
| 2026-11-08 | Whole KB in a cached prompt instead of a retrieval index | ~15 articles fit easily; prompt caching keeps it cheap. Add hybrid search when the KB grows | pgvector / hybrid search from day one |
| 2026-11-08 | ~15 KB articles, ~60 conversations (PRD proposed 40 / 300) | Keeps API cost low and makes a manual spot audit of labels realistic | Full PRD size |
| 2026-11-08 | Regression testing deferred to phase 2 | Needs a simulated customer and a hosted bot. Biggest build, and it depends on the graders being proven first | Build in MVP |
| 2026-11-08 | Fictional company: Tarang Electronics, Indian D2C electronics | Lots of numbers (days, fees, amounts) where hallucinations are easy to plant and costly. Matches Indian CX context | Generic US SaaS |
| 2026-11-08 | Deliberately similar KB article pairs (prepaid vs COD returns, Care Standard vs Care Pro) | Lets us plant "wrong article" faults realistically | — |
