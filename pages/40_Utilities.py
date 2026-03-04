import streamlit as st

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import initialize_session_state, render_sidebar_navigation

st.set_page_config(page_title="Learning Tools", page_icon="🧰", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/40_Utilities.py")

st.title("🧰 Learning Tools")
st.info("Utilities has been merged into Learning Tools.")
st.page_link("pages/10_Tools.py", label="Open Learning Tools")

if st.button("Go to Learning Tools", type="primary", use_container_width=True):
    st.switch_page("pages/10_Tools.py")
