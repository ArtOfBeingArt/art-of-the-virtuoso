import random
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

st.set_page_config(page_title="Random Note Challenge", page_icon="🎲", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/04_Random_Note_Challenge.py")
apply_mobile_practice_styles()

mark_daily_practice_presence(
    module="Random Note Challenge",
    source="auto_random_note_open",
    feedback="Visited Random Note Challenge",
)

st.title("🎲 Random Note Challenge")
st.write("Generate a random note, then head to Pitch Analysis for a recognition check.")

challenge_col1, challenge_col2 = st.columns([2, 1])
with challenge_col1:
    if st.button("🎲 Generate Random Note", use_container_width=True, type="primary"):
        note_names = ["C", "D", "E", "F", "G", "A", "B"]
        octaves = [3, 4, 5]
        random_note = f"{random.choice(note_names)}{random.choice(octaves)}"
        st.session_state['pitch_challenge_note'] = random_note
        st.session_state['target_key'] = random_note
        log_practice_attempt(
            module="Random Note Challenge",
            source="random_note_generated",
            is_correct=True,
            target_note=random_note,
            feedback="Generated random target note",
        )
        st.rerun()

with challenge_col2:
    if st.session_state.get('pitch_challenge_note'):
        if st.button("Clear Challenge", use_container_width=True):
            st.session_state.pop('pitch_challenge_note', None)
            st.session_state.pop('target_key', None)
            st.rerun()

if st.session_state.get('pitch_challenge_note'):
    target_note = st.session_state['pitch_challenge_note']
    st.markdown(f"""<div style='text-align: center; padding: 30px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; margin: 20px 0;'>
        <h1 style='color: white; font-size: 72px; margin: 0; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);'>{target_note}</h1>
        <p style='color: rgba(255,255,255,0.9); font-size: 18px; margin-top: 10px;'>Your target note</p>
    </div>""", unsafe_allow_html=True)
    st.caption("Open Pitch Analysis to record and run a recognition check.")

show_recommended_next(
    page_path="pages/05_Pitch_Analysis.py",
    label="Run recognition check",
)
