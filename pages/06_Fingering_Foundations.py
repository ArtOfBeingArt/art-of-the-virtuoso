import random
import streamlit as st

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    initialize_session_state,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_page_quickstart,
    show_recommended_next,
    show_piano_map,
    log_practice_attempt,
    mark_daily_practice_presence,
)

st.set_page_config(page_title="Fingering Foundations", page_icon="✋", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/06_Fingering_Foundations.py")
apply_mobile_practice_styles()

mark_daily_practice_presence(
    module="Fingering Foundations",
    source="auto_fingering_open",
    feedback="Visited Fingering Foundations",
)

st.title("✋ Fingering Foundations")
st.write("Build reliable finger habits before speed work.")

show_page_quickstart(
    title="How to use Fingering Foundations",
    steps=[
        "Memorize one-finger-per-key in C position.",
        "Do the random finger cue drill for 1-2 minutes.",
        "Move to Pentascales and keep the same fingering logic.",
    ],
    tip="Accuracy and relaxed hand shape matter more than speed.",
)

if st.button("🎹 Open Piano Reference", use_container_width=True):
    show_piano_map()

st.divider()

st.subheader("C Position Finger Map (Right Hand)")
st.info("C4=1, D4=2, E4=3, F4=4, G4=5")
st.caption("Left hand mirror: C4=5, D4=4, E4=3, F4=2, G4=1")

st.subheader("Random Finger Cue Drill")
if 'finger_foundation_target' not in st.session_state:
    st.session_state['finger_foundation_target'] = None

if st.button("Generate Finger Cue", use_container_width=True, type="primary"):
    finger = random.choice([1, 2, 3, 4, 5])
    note_map = {1: "C4", 2: "D4", 3: "E4", 4: "F4", 5: "G4"}
    st.session_state['finger_foundation_target'] = (finger, note_map[finger])
    log_practice_attempt(
        module="Fingering Foundations",
        source="finger_cue_generated",
        is_correct=True,
        target_note=note_map[finger],
        feedback=f"Generated finger cue {finger}->{note_map[finger]}",
    )
    st.rerun()

if st.session_state.get('finger_foundation_target'):
    finger, note = st.session_state['finger_foundation_target']
    st.success(f"Use finger **{finger}** on **{note}** (RH C-position).")
    st.caption("Fingering tip: Keep unused fingers lightly resting on nearby keys.")

show_recommended_next(
    page_path="pages/03_Pentascales.py",
    label="Apply this in Pentascales",
)
