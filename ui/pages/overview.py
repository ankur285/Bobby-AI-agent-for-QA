import streamlit as st

from bobby import config
from bobby.ui_data import total_cost
from ui.common import get_bundle, issue_label

b = get_bundle()
r = b.report

st.title("Overview")
st.markdown(
    "Bobby reads an AI support agent's conversations and finds **where the agent fails and who should fix it**. "
    "It checks two things human-QA scorecards miss: **hallucinations against the knowledge base** "
    "(each claim checked against the KB, with the passage quoted as evidence) and **handoff quality** "
    "(did the bot hand off to a human when the escalation policy says it should)."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Conversations graded", r.conversations_graded)
c2.metric("With a material issue", r.conversations_with_issues)
c3.metric("Issue groups", len(r.groups))
c4.metric("Grading cost", f"${total_cost(b):.2f}")

st.subheader(f"Top {config.REPORT_TOP_N} fixes")
if r.groups:
    st.dataframe(
        [
            {"#": i, "Issue": issue_label(g.issue_type), "Topic": g.topic_title, "Owner": g.owner,
             "Conversations": len(g.conversation_ids), "Occurrences": g.occurrences}
            for i, g in enumerate(r.groups[: config.REPORT_TOP_N], start=1)
        ],
        hide_index=True,
        width="stretch",
    )
    st.page_link("ui/pages/report.py", label="See the full improvement report")
else:
    st.success("No material issues found.")

with st.expander("How Bobby works"):
    st.markdown(
        "1. **Extract:** a cheap model (Haiku) splits each bot reply into factual claims.\n"
        "2. **Verify:** a stronger model (Opus) judges each claim against the KB and quotes evidence. "
        "Code checks every quote really exists in the KB.\n"
        "3. **Classify:** code routes each failure to an owner: *KB gap* (content team), "
        "*retrieval miss* (search tuning), *generation error* (prompt or model).\n"
        "4. **Handoff:** one judge call applies the escalation policy; code turns its answers into a verdict "
        "(correct, missed, late, unnecessary) and checks the handoff note.\n"
        "5. **Measure itself:** the data has planted faults with a known answer key, so the graders' own "
        "accuracy is measured (see *Grader accuracy*)."
    )
