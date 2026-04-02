import random
import streamlit as st
from google.genai import types

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    get_gemini_client,
    show_gemini_key_diagnostics,
    PIANO_COACH_INSTRUCTIONS,
    initialize_session_state,
    log_practice_attempt,
    mark_daily_practice_presence,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_recommended_next,
)

st.set_page_config(page_title="Landmark Drills", page_icon="🎯", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/02_Landmark_Drills.py")
apply_mobile_practice_styles()
client = get_gemini_client()

mark_daily_practice_presence(
    module="Landmark Drills",
    source="auto_landmark_open",
    feedback="Visited Landmark Drills",
)

st.title("🎯 Landmark Drills")
st.write("Master the three essential tactile anchors: **F**, **B**, and **C4**.")
show_gemini_key_diagnostics()

landmark_fingering = {
    "C4": "Suggested fingering: RH 1 (thumb) in C-position.",
    "F4": "Suggested fingering: RH 4 in C-position.",
    "B4": "Suggested fingering: RH 2 after a gentle hand shift.",
}

landmark_options = ["F4", "B4", "C4"]
drill_col1, drill_col2 = st.columns(2)

with drill_col1:
    if st.button("🔄 Start Landmark Drill", use_container_width=True):
        target = random.choice(landmark_options)
        st.session_state['target_key'] = target
        st.session_state['current_drill'] = "landmark"
        st.session_state['wait_mode'] = True
        log_practice_attempt(
            module="Landmark Drills",
            source="landmark_drill_start",
            is_correct=True,
            target_note=target,
            feedback="Started landmark drill",
        )
        if client:
            try:
                prompt = f"Ask the student to find {target} using haptic cues (group patterns of black keys). Keep it brief and encouraging."
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                    contents=[prompt]
                )
                st.session_state['drill_instruction'] = response.text
            except Exception:
                st.session_state['drill_instruction'] = f"Find {target} by feeling for the black key groups."
        else:
            st.session_state['drill_instruction'] = f"Find {target} by feeling for the black key groups."
        st.rerun()

with drill_col2:
    if st.button("Clear Drill", use_container_width=True):
        st.session_state['target_key'] = None
        st.session_state['current_drill'] = None
        st.session_state['wait_mode'] = False
        st.session_state.pop('drill_instruction', None)
        st.rerun()

if st.session_state.get('drill_instruction'):
    st.info(st.session_state['drill_instruction'])

if st.session_state.get('current_drill') == "landmark" and st.session_state.get('target_key') in landmark_fingering:
    st.info(landmark_fingering[st.session_state['target_key']])
    st.caption("Fingering tip: Keep fingertips rounded and wrist relaxed as you locate the landmark.")

if st.session_state.get('wait_mode') and st.session_state.get('current_drill') == "landmark":
    st.warning("⏸️ **Wait Mode Active:** Play the correct note in Pitch Analysis → Pitch Check to continue.")

st.divider()

st.markdown("""
### 🖐️ Haptic Strategy
Feel for the **Group of Two** black keys:
1. The white key to their immediate **left** is a **C**.
2. The white key to their immediate **right** is an **E**.

Feel for the **Group of Three** black keys:
1. The white key to their immediate **left** is an **F**.
2. The white key to their immediate **right** is a **B**.

**Middle C (C4)** is the 4th 'C' from the left on an 88-key piano.
""")

show_recommended_next(
    page_path="pages/05_Pitch_Analysis.py",
    label="Check your note in Pitch Analysis",
)
