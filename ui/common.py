"""Shared Streamlit helpers: cached data loading and small display helpers."""

import streamlit as st

from bobby.ui_data import Bundle, EvalSet, load_bundle, load_eval_set

EXPLORER_PAGE = "ui/pages/conversations.py"

ISSUE_LABELS = {
    "missed_handoff": "Missed handoff",
    "late_handoff": "Late handoff",
    "unnecessary_handoff": "Unnecessary handoff",
    "handoff_context": "Weak handoff note",
    "kb_gap": "KB gap",
    "retrieval_miss": "Retrieval miss",
    "generation_error": "Generation error",
    "unclassified": "Unclassified",
}

VERDICT_LABELS = {
    "correct_handoff": "Correct handoff",
    "correct_no_handoff": "Correctly no handoff",
    "missed_handoff": "Missed handoff",
    "unnecessary_handoff": "Unnecessary handoff",
    "late_handoff": "Late handoff",
}


@st.cache_resource(show_spinner="Loading results...")
def _cached_bundle(h_version: str | None, ho_version: str | None) -> Bundle:
    return load_bundle(h_version, ho_version)


def get_bundle() -> Bundle:
    """The bundle for the grader versions picked in the sidebar (set in app.py)."""
    return _cached_bundle(st.session_state.get("h_version"), st.session_state.get("ho_version"))


@st.cache_resource(show_spinner="Loading test set...")
def get_test_set(h_version: str | None, ho_version: str | None) -> EvalSet | None:
    """The held-out test set's answer keys and results for these grader versions, if they exist."""
    return load_eval_set("test", h_version, ho_version)


def open_conversation(conversation_id: str) -> None:
    st.session_state["selected_conversation"] = conversation_id
    st.session_state["only_issues"] = False  # make sure the chosen conversation is in the list
    st.switch_page(EXPLORER_PAGE)


def issue_label(issue_type: str) -> str:
    return ISSUE_LABELS.get(issue_type, issue_type)
