import streamlit as st

from utils import initialize_session_state, show_utilities_note, render_sidebar_navigation, show_page_quickstart, show_recommended_next

st.set_page_config(page_title="Art of the Virtuoso", page_icon="🎹", layout="wide")
initialize_session_state()
render_sidebar_navigation("main.py")

st.title("🎹 Art of the Virtuoso")
st.write("Welcome. This home page is your simple dashboard.")
show_utilities_note()

show_page_quickstart(
    title="First Session (2-5 minutes)",
    steps=[
        "Open Practice Rooms and choose Landmark or Random Note.",
        "Go to Pitch Analysis for a quick note-recognition skills check.",
        "Open Learning Tools for extra drills (Rhythm/Theory/Pitch Visualizer).",
        "Return to Progress to see streak, accuracy, and focus notes.",
    ],
    tip="If you are on mobile, open navigation from the menu (hamburger) icon.",
)

start_col1, start_col2 = st.columns(2)
with start_col1:
    st.page_link("pages/01_Practice_Rooms.py", label="🚀 Start Practice Rooms")
with start_col2:
    st.page_link("pages/05_Pitch_Analysis.py", label="🎤 Open Pitch Analysis")

st.markdown("---")

# --- TOP-LEVEL STATS ---
accuracy_data = st.session_state.get("accuracy", {})
total_correct = sum(v.get("correct", 0) for v in accuracy_data.values())
total_incorrect = sum(v.get("incorrect", 0) for v in accuracy_data.values())
total_attempts = total_correct + total_incorrect
mastered_keys = [k for k, v in accuracy_data.items() if v.get("correct", 0) >= 3]

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("🔥 Daily Practice Streak", f"{st.session_state.get('streak_count', 0)} days")
with col2:
    st.metric("🎯 Total Attempts", total_attempts)
with col3:
    accuracy_pct = (total_correct / total_attempts * 100) if total_attempts else 0
    st.metric("✅ Accuracy", f"{accuracy_pct:.1f}%")
with col4:
    st.metric("🏆 Keys Mastered", len(mastered_keys))

st.markdown("---")

# --- STARTER-FRIENDLY ORIENTATION ---
st.subheader("Start Here")
st.caption("Use the sidebar/menu to open each page. Main page = overview. Practice Rooms = action.")

c1, c2 = st.columns(2)
with c1:
    st.write("**Core Practice**")
    st.write("- Practice Rooms")
    st.write("- Learning Tools")
    st.write("- Songs")
with c2:
    st.write("**Tracking & Support**")
    st.write("- Progress")

st.markdown("---")

if total_attempts == 0:
    st.info("No practice data yet. Start with Practice Rooms, then return here to track progress.")
else:
    focus_keys = [k for k, v in accuracy_data.items() if v.get("incorrect", 0) >= 2][:8]
    if focus_keys:
        st.warning("Suggested focus keys: " + ", ".join(focus_keys))
    else:
        st.success("Great momentum. No high-friction keys detected right now.")

show_recommended_next(
    page_path="pages/01_Practice_Rooms.py",
    label="Go to Practice Rooms",
    context="Start drills and set a target note.",
)
