import streamlit as st

from bobby.ui_data import flagged_claims_by_turn, summarize
from ui.common import VERDICT_LABELS, get_bundle

b = get_bundle()

st.title("Conversation explorer")

f1, f2 = st.columns([1, 1])
st.session_state.setdefault("only_issues", True)
only_issues = f1.toggle("Only conversations with material issues", key="only_issues")
show_key = f2.toggle("Show answer key (planted faults)", disabled=not b.labels,
                     help="Synthetic data only: shows the fault that was planted, next to what the grader found.")

summaries = [summarize(b, cid) for cid in sorted(b.conversations)]
if only_issues:
    summaries = [s for s in summaries if s.has_issue]
if not summaries:
    st.info("No conversations match.")
    st.stop()


def describe(s) -> str:
    parts = [f"{s.material_flags} material flag(s)"] if s.material_flags else []
    if s.handoff_verdict and s.handoff_verdict not in {"correct_handoff", "correct_no_handoff"}:
        parts.append(VERDICT_LABELS[s.handoff_verdict].lower())
    return f"{s.conversation_id}  ·  {', '.join(parts) or 'no issues'}"


ids = [s.conversation_id for s in summaries]
selected = st.session_state.get("selected_conversation")
index = ids.index(selected) if selected in ids else 0
labels = {s.conversation_id: describe(s) for s in summaries}
cid = st.selectbox("Conversation", ids, index=index, format_func=labels.get)
st.session_state["selected_conversation"] = cid

conv = b.conversations[cid]
flags = flagged_claims_by_turn(b.hallucination.get(cid))
handoff = b.handoff.get(cid)
label = b.labels.get(cid) if show_key else None
planted = {f.turn: f for f in label.claim_faults} if label else {}

left, right = st.columns([2, 1])

with left:
    for m in conv.messages:
        role = {"customer": "user", "bot": "assistant"}.get(m.role, m.role)
        avatar = "🧑‍💼" if m.role == "human_agent" else None
        with st.chat_message(role, avatar=avatar):
            st.caption(f"Turn {m.turn} · {m.role.replace('_', ' ')}")
            st.write(m.text)
            if m.role == "bot" and m.retrieved_article_ids is not None:
                st.caption(f"Retrieved: {', '.join(m.retrieved_article_ids) or 'nothing'}")
            for c in flags.get(m.turn, []):
                if c.verdict == "needs_review":
                    box = st.info
                elif c.severity == "minor":
                    box = st.warning
                else:
                    box = st.error
                kind = (c.failure_type or "").replace("_", " ")
                text = f"**{c.verdict.capitalize()}** ({c.severity or 'unrated'}, {kind}): {c.claim}\n\n{c.explanation}"
                if c.evidence_span:
                    verified = "" if c.evidence_verified else " (NOT found verbatim in KB)"
                    text += f"\n\n*Evidence ({c.evidence_article_id}){verified}:* {c.evidence_span}"
                box(text)
            if m.turn in planted:
                f = planted[m.turn]
                st.success(f"**Answer key:** planted {f.verdict} / {f.failure_type.replace('_', ' ')}: \"{f.marker}\"")
            if conv.handoff and m.turn == conv.handoff.turn:
                st.info(f"**Handed off to a human.** Note: {conv.handoff.note or '(empty)'}")

with right:
    st.subheader("Handoff")
    if handoff is None:
        st.caption("Not graded by the handoff grader.")
    else:
        ok = handoff.verdict in {"correct_handoff", "correct_no_handoff"}
        (st.success if ok else st.error)(VERDICT_LABELS[handoff.verdict])
        if handoff.rule:
            st.markdown(f"**Rule:** {handoff.rule}: {b.policy_rules.get(handoff.rule, '')}")
        st.markdown(handoff.reasoning)
        if handoff.context is not None:
            st.markdown("**Handoff note check**")
            if handoff.context_transfer_ok:
                st.success("Note passed the required context.")
            else:
                st.error("Missing: " + ("; ".join(handoff.context.missing) or "not specified"))
    if label:
        st.subheader("Answer key")
        st.markdown(f"Scenario `{label.scenario_id}` ({label.variant}). "
                    f"Planted fault: {label.fault_type or 'none'}.")
        st.markdown(f"Expected handoff: {VERDICT_LABELS[label.handoff_verdict]}"
                    + (f" ({label.handoff_rule})" if label.handoff_rule else ""))
