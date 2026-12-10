import streamlit as st

from bobby.evaluation import HANDOFF_VERDICTS, evaluate_handoff, evaluate_hallucination
from ui.common import VERDICT_LABELS, get_bundle, get_test_set

b = get_bundle()

st.title("Grader accuracy")
st.caption("The synthetic conversations have planted faults with a known answer key, "
           "so Bobby measures how well its own graders find them.")

if not b.labels:
    st.info("No answer key (data/labels.jsonl), so accuracy can't be measured. This is expected for real transcripts.")
    st.stop()


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "n/a"


if b.hallucination:
    labels = [l for l in b.labels.values() if l.conversation_id in b.hallucination]
    results = list(b.hallucination.values())
    ev = evaluate_hallucination(labels, results, material_only=True)
    strict = evaluate_hallucination(labels, results)
    reviewed_labels = [b.reviewed_labels[l.conversation_id] for l in labels if l.conversation_id in b.reviewed_labels]
    rev = evaluate_hallucination(reviewed_labels, results, material_only=True) if reviewed_labels else None

    st.header(f"Hallucination grader ({b.hallucination_version})")
    st.warning("These numbers are optimistic: the grader prompt was tuned on this same set of conversations. "
               "See the held-out test set at the bottom of this page for how it does on unseen conversations.")
    cols = st.columns(5 if rev else 4)
    cols[0].metric("Recall (planted faults caught)", pct(ev.caught, ev.planted), f"{ev.caught}/{ev.planted}",
                   delta_color="off")
    cols[1].metric("Precision, strict (material flags)", pct(ev.flags_on_planted_turns, ev.flags_total),
                   f"{ev.flags_on_planted_turns}/{ev.flags_total}", delta_color="off")
    if rev:
        cols[2].metric("Precision after answer-key review", pct(rev.flags_on_planted_turns, rev.flags_total),
                       f"{rev.flags_on_planted_turns}/{rev.flags_total}", delta_color="off")
    cols[-2].metric("Clean conversations falsely flagged (strict)", pct(ev.clean_convs_flagged, ev.clean_convs_total),
                    f"{ev.clean_convs_flagged}/{ev.clean_convs_total}", delta_color="off")
    cols[-1].metric("Evidence quotes verified", pct(strict.evidence_verified, strict.evidence_checked),
                    f"{strict.evidence_verified}/{strict.evidence_checked}", delta_color="off")
    st.caption("Strict: a flag counts as correct only if it lands on a planted fault.")
    if rev:
        st.caption(f"After review: every material flag with no planted fault was ruled on by hand "
                   f"(review/answer-key-review.md). {rev.flags_on_review_faults} were real errors the answer key "
                   f"was missing, so they count as correct; {rev.flags_excluded} were left out as debatable; the rest "
                   f"stay false positives. Recall is unchanged because review-found errors don't count towards it. "
                   f"Clean conversations falsely flagged after review: "
                   f"{rev.clean_convs_flagged}/{rev.clean_convs_total}.")

    st.dataframe(
        [{"Fault type": name, "Planted": s.planted, "Caught": s.caught,
          "Failure type right": f"{s.failure_type_correct}/{s.caught}"}
         for name, s in sorted(ev.by_fault_type.items())],
        hide_index=True,
    )
    with st.expander(f"Missed planted faults ({len(ev.missed)})"):
        for m in ev.missed:
            st.markdown(f"- `{m['scenario']}` {m['fault']}, turn {m['turn']}: planted \"{m['marker']}\"")
        if not ev.missed:
            st.write("None.")
    with st.expander(f"Material flags with no planted fault ({len(ev.unmatched_flags)}): grader error or answer-key gap"):
        for u in ev.unmatched_flags:
            st.markdown(f"- `{u['scenario']}/{u['variant']}` turn {u['turn']}, {u['verdict']}: {u['claim']}  \n"
                        f"  *{u['explanation']}*")

if b.handoff:
    hev = evaluate_handoff(list(b.labels.values()), list(b.handoff.values()))
    hrev = evaluate_handoff(list(b.reviewed_labels.values()), list(b.handoff.values())) if b.reviewed_labels else None
    st.header(f"Handoff grader ({b.handoff_version})")
    cols = st.columns(4 if hrev else 3)
    cols[0].metric("Verdicts matching answer key (strict)", pct(hev.correct, hev.total), f"{hev.correct}/{hev.total}",
                   delta_color="off")
    if hrev:
        cols[1].metric("Verdicts after answer-key review", pct(hrev.correct, hrev.total),
                       f"{hrev.correct}/{hrev.total}", delta_color="off")
    cols[-2].metric("Missed handoffs graded as fine", hev.missed_scored_correct, help="The costliest grader mistake.")
    cols[-1].metric("Handoff-note checks correct", pct(hev.context_correct, hev.context_checked),
                    f"{hev.context_correct}/{hev.context_checked}", delta_color="off")

    st.markdown("**Confusion matrix** (rows = answer key, columns = grader)")
    st.dataframe(
        [{"Answer key": VERDICT_LABELS[exp], **{VERDICT_LABELS[p]: hev.confusion.get((exp, p), 0) for p in HANDOFF_VERDICTS}}
         for exp in HANDOFF_VERDICTS if any(hev.confusion.get((exp, p), 0) for p in HANDOFF_VERDICTS)],
        hide_index=True,
    )
    with st.expander(f"Disagreements ({len(hev.errors)}): grader error or label error"):
        for e in hev.errors:
            st.markdown(f"- `{e['scenario']}/{e['variant']}`: answer key {e['expected']}, grader {e['predicted']} "
                        f"({e['rule']})  \n  *{e['reasoning']}*")


def score_row(name: str, strict: tuple[int, int], reviewed: tuple[int, int] | None, as_pct: bool = True) -> dict:
    def fmt(n: int, d: int) -> str:
        return f"{n}/{d} ({pct(n, d)})" if as_pct else f"{n}/{d}"
    return {"Measure": name, "Strict": fmt(*strict), "After answer-key review": fmt(*reviewed) if reviewed else "n/a"}


test = get_test_set(b.hallucination_version, b.handoff_version)
if test:
    st.header("Held-out test set")
    st.caption("Conversations from 12 new scenarios, generated after both graders were frozen and graded once. "
               "The graders were never tuned on them, so these numbers show how well the graders generalise. "
               "Disagreements were ruled on by hand in review/test-answer-key-review.md.")
    rows = []
    if test.hallucination:
        graded = {r.conversation_id for r in test.hallucination}
        t_labels = [l for l in test.labels if l.conversation_id in graded]
        t_rev_labels = [l for l in test.reviewed_labels if l.conversation_id in graded]
        t_ev = evaluate_hallucination(t_labels, test.hallucination, material_only=True)
        t_rev = evaluate_hallucination(t_rev_labels, test.hallucination, material_only=True) if t_rev_labels else None
        rows += [
            score_row("Hallucination recall (planted faults caught)", (t_ev.caught, t_ev.planted),
                      (t_rev.caught, t_rev.planted) if t_rev else None),
            score_row("Hallucination precision (material flags)", (t_ev.flags_on_planted_turns, t_ev.flags_total),
                      (t_rev.flags_on_planted_turns, t_rev.flags_total) if t_rev else None),
            score_row("Clean conversations falsely flagged", (t_ev.clean_convs_flagged, t_ev.clean_convs_total),
                      (t_rev.clean_convs_flagged, t_rev.clean_convs_total) if t_rev else None, as_pct=False),
        ]
    if test.handoff:
        t_hev = evaluate_handoff(test.labels, test.handoff)
        t_hrev = evaluate_handoff(test.reviewed_labels, test.handoff) if test.reviewed_labels else None
        rows.append(score_row("Handoff verdicts matching the answer key", (t_hev.correct, t_hev.total),
                              (t_hrev.correct, t_hrev.total) if t_hrev else None))
    st.dataframe(rows, hide_index=True)
