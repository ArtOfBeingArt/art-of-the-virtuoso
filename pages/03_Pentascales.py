import streamlit as st

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    initialize_session_state,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_recommended_next,
    log_practice_attempt,
    mark_daily_practice_presence,
)

st.set_page_config(page_title="Pentascales", page_icon="🎼", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/03_Pentascales.py")
apply_mobile_practice_styles()

mark_daily_practice_presence(
    module="Pentascales",
    source="auto_pentascales_open",
    feedback="Visited Pentascales",
)

st.title("🎼 Pentascales")
st.write("Build dexterity with five-finger patterns.")

st.info("**Fingering (5-note pattern):** RH up 1-2-3-4-5, RH down 5-4-3-2-1 • LH up 5-4-3-2-1, LH down 1-2-3-4-5")
st.caption("Fingering tip: Keep one finger per key and avoid collapsing knuckles.")

pentascales = {
    "C Pentascale": ["C4", "D4", "E4", "F4", "G4"],
    "G Pentascale": ["G4", "A4", "B4", "C5", "D5"],
    "F Pentascale": ["F4", "G4", "A4", "A#4", "C5"]
}

penta_col1, penta_col2 = st.columns(2)
with penta_col1:
    selected_penta = st.selectbox("Choose a pentascale:", list(pentascales.keys()))

with penta_col2:
    if st.button("🎵 Start Pentascale Drill", use_container_width=True):
        pattern = pentascales[selected_penta]
        st.session_state['target_key'] = pattern[0]
        st.session_state['current_drill'] = "pentascale"
        st.session_state['pentascale_pattern'] = pattern
        st.session_state['pentascale_index'] = 0
        st.session_state['wait_mode'] = True
        st.session_state['drill_instruction'] = f"Play the {selected_penta}: {' → '.join(pattern)}"
        log_practice_attempt(
            module="Pentascales",
            source="pentascale_drill_start",
            is_correct=True,
            target_note=pattern[0],
            feedback=f"Started {selected_penta}",
        )
        st.rerun()

if st.session_state.get('pentascale_pattern') and st.session_state.get('current_drill') == "pentascale":
    pattern = st.session_state['pentascale_pattern']
    idx = st.session_state.get('pentascale_index', 0)
    st.info(f"**Pattern:** {' → '.join(pattern)}")
    if idx < len(pattern):
        st.write(f"**Next note:** {pattern[idx]}")
        st.caption("Use Pitch Analysis → Pitch Check to verify each note and advance automatically.")

clear_col1, clear_col2 = st.columns([1, 2])
with clear_col1:
    if st.button("Clear Pentascale", use_container_width=True):
        st.session_state.pop('pentascale_pattern', None)
        st.session_state['pentascale_index'] = 0
        st.session_state['target_key'] = None
        st.session_state['current_drill'] = None
        st.session_state['wait_mode'] = False
        st.session_state.pop('drill_instruction', None)
        st.rerun()

show_recommended_next(
    page_path="pages/05_Pitch_Analysis.py",
    label="Verify your pentascale notes",
)
