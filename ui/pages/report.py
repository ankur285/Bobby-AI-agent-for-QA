import streamlit as st

from ui.common import get_bundle, issue_label, open_conversation

b = get_bundle()
r = b.report

st.title("Improvement report")
st.caption("Material issues grouped by owner and topic, most urgent first. "
           "Missed handoffs rank highest because the customer is left stuck.")

owners = list(r.by_owner())
types = sorted({g.issue_type for g in r.groups}, key=issue_label)
f1, f2 = st.columns(2)
chosen_owners = f1.multiselect("Owner", owners, default=owners)
chosen_types = f2.multiselect("Issue type", types, default=types, format_func=issue_label)
show_minor = st.toggle("Include minor issues (harmless details the KB doesn't state)")

groups = [g for g in r.groups if g.owner in chosen_owners and g.issue_type in chosen_types]
if show_minor:
    groups += [g for g in r.minor_groups if g.owner in chosen_owners and g.issue_type in chosen_types]

if not groups:
    st.info("No issues match these filters.")

for gi, g in enumerate(groups):
    minor = g in r.minor_groups
    title = (f"{'(minor) ' if minor else ''}**{issue_label(g.issue_type)}**: {g.topic_title} "
             f"· {len(g.conversation_ids)} conversation(s) · {g.owner}")
    with st.expander(title):
        st.markdown(f"**Fix:** {g.fix}")
        st.caption(f"{g.occurrences} occurrence(s). Topic id: `{g.topic_id}`. Showing {len(g.examples)} example(s).")
        for ei, e in enumerate(g.examples):
            st.divider()
            turn = f", turn {e.turn}" if e.turn else ""
            st.markdown(f"`{e.conversation_id}`{turn}")
            st.markdown(f"> **Bot:** {e.bot_quote}")
            if e.evidence:
                if e.evidence_verified is False:
                    st.warning(f"Evidence (quote NOT found verbatim in the KB): {e.evidence}")
                else:
                    st.markdown(f"**Evidence:** {e.evidence}")
            st.markdown(f"**Why:** {e.detail}")
            if st.button("Open conversation", key=f"open-{gi}-{ei}"):
                open_conversation(e.conversation_id)
