import streamlit as st

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import initialize_session_state, show_piano_map, show_utilities_note, render_sidebar_navigation, apply_mobile_practice_styles, show_page_quickstart, show_recommended_next

st.set_page_config(page_title="Practice Rooms", page_icon="🎹", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/01_Practice_Rooms.py")
apply_mobile_practice_styles()

st.title("🎹 Practice Rooms")
st.write("Choose a room from the sidebar/menu and focus on one skill at a time.")
show_utilities_note()

show_page_quickstart(
    title="How to use Practice Rooms",
    steps=[
        "Start with Landmark Drills or Random Note Challenge.",
        "Then open Pitch Analysis for a note-recognition skills check.",
        "Use Fingering Foundations to lock in one-finger-per-key habits.",
        "Use Pentascales for step-by-step finger pattern reps.",
    ],
    tip="Your target note carries across rooms automatically.",
)

col1, col2 = st.columns([3, 1])
with col1:
    st.metric("🔥 Daily Practice Streak", f"{st.session_state.get('streak_count', 0)} days")
with col2:
    if st.button("🎹 Open Piano Reference", use_container_width=True, type="primary"):
        show_piano_map()

st.divider()

st.subheader("Available Rooms")
st.page_link("pages/02_Landmark_Drills.py", label="🎯 Landmark Drills")
st.page_link("pages/03_Pentascales.py", label="🎼 Pentascales")
st.page_link("pages/04_Random_Note_Challenge.py", label="🎲 Random Note Challenge")
st.page_link("pages/05_Pitch_Analysis.py", label="🎤 Pitch Analysis")
st.page_link("pages/06_Fingering_Foundations.py", label="✋ Fingering Foundations")
st.caption("Includes: Visual Pitch Analyzer, Pitch Check, Sing Then Play, and Touch Lab.")

show_recommended_next(
    page_path="pages/05_Pitch_Analysis.py",
    label="Open Pitch Analysis",
    context="After choosing a room, run a quick pitch-recognition check to lock in the rep.",
)
