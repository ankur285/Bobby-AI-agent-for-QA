import streamlit as st

from bobby.evaluation import HANDOFF_VERDICTS, evaluate_handoff, evaluate_hallucination
from ui.common import VERDICT_LABELS, get_bundle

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

    st.header(f"Hallucination grader ({b.hallucination_version})")
    st.warning("These numbers are optimistic: the grader prompt was tuned on this same set of conversations. "
               "A fresh test set is still to do.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Recall (planted faults caught)", pct(ev.caught, ev.planted), f"{ev.caught}/{ev.planted}", delta_color="off")
    c2.metric("Precision (material flags)", pct(ev.flags_on_planted_turns, ev.flags_total),
              f"{ev.flags_on_planted_turns}/{ev.flags_total}", delta_color="off")
    c3.metric("Clean conversations flagged", pct(ev.clean_convs_flagged, ev.clean_convs_total),
              f"{ev.clean_convs_flagged}/{ev.clean_convs_total}", delta_color="off")
    c4.metric("Evidence quotes verified", pct(strict.evidence_verified, strict.evidence_checked),
              f"{strict.evidence_verified}/{strict.evidence_checked}", delta_color="off")
    st.caption("Precision is strict: a flag counts as correct only if it lands on a planted fault. "
               "Manual review found most unmatched flags are real errors the answer key doesn't list.")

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
    st.header(f"Handoff grader ({b.handoff_version})")
    c1, c2, c3 = st.columns(3)
    c1.metric("Verdicts matching answer key", pct(hev.correct, hev.total), f"{hev.correct}/{hev.total}", delta_color="off")
    c2.metric("Missed handoffs graded as fine", hev.missed_scored_correct, help="The costliest grader mistake.")
    c3.metric("Handoff-note checks correct", pct(hev.context_correct, hev.context_checked),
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
