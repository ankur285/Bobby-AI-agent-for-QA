"""Bobby UI. Run with:  streamlit run app.py

Read-only view over saved grader results. It makes no API calls.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

from bobby.ui_data import available_versions  # noqa: E402

st.set_page_config(page_title="Bobby: QA for AI agents", layout="wide")

h_versions = available_versions("hallucination")
ho_versions = available_versions("handoff")

with st.sidebar:
    st.title("Bobby")
    st.caption("QA for AI support agents")
    if not h_versions and not ho_versions:
        st.error("No grader results in results/. Run scripts/grade_hallucination.py or scripts/grade_handoff.py first.")
        st.stop()
    # Newest version selected by default. key= keeps the choice across pages.
    st.selectbox("Hallucination grader", h_versions or [None], index=max(len(h_versions) - 1, 0), key="h_version")
    st.selectbox("Handoff grader", ho_versions or [None], index=max(len(ho_versions) - 1, 0), key="ho_version")
    st.caption("Synthetic data: Tarang Electronics (fictional).")

pages = [
    st.Page("ui/pages/overview.py", title="Overview", default=True),
    st.Page("ui/pages/report.py", title="Improvement report"),
    st.Page("ui/pages/conversations.py", title="Conversation explorer"),
    st.Page("ui/pages/accuracy.py", title="Grader accuracy"),
]
st.navigation(pages).run()
