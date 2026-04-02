import streamlit as st
from datetime import datetime

from utils import (
    initialize_session_state,
    show_utilities_note,
    render_sidebar_navigation,
    show_page_quickstart,
    show_recommended_next,
    get_or_create_daily_briefing,
    get_last_practice_timestamp,
)

st.set_page_config(page_title="Art of the Virtuoso", page_icon="🎹", layout="wide")
initialize_session_state()
render_sidebar_navigation("main.py")

learning_mode = st.session_state.get("experience_mode", "Beginner")
briefing, briefing_summary, creation_info = get_or_create_daily_briefing(limit=300)

st.markdown(
    """
    <style>
    .st-key-jazz_start_btn button,
    .st-key-jazz_goodbye_btn button,
    .st-key-jazz_refresh_btn button,
    .st-key-jazz_return_btn button {
        min-height: 2.6rem;
        font-weight: 600;
    }
    .st-key-jazz_start_btn button {
        background-color: #15803d;
        color: #ffffff;
        border: 1px solid #14532d;
    }
    .st-key-jazz_start_btn button:hover {
        background-color: #166534;
        color: #ffffff;
    }
    .st-key-jazz_goodbye_btn button {
        background-color: #b91c1c;
        color: #ffffff;
        border: 1px solid #7f1d1d;
    }
    .st-key-jazz_goodbye_btn button:hover {
        background-color: #991b1b;
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.chat_message("assistant", avatar="😼"):
    st.markdown("### Daily Briefing")
    st.markdown(briefing)

st.page_link(
    "pages/00_AI_Mentor.py",
    label="😼 Open AI Mentor",
    use_container_width=True,
)

if st.button("Start Practice", use_container_width=True, key="jazz_start_btn"):
    st.switch_page("pages/01_Practice_Rooms.py")

if creation_info[0] and creation_info[1]:
    st.caption(creation_info[1])

if st.button("Regenerate Briefing", use_container_width=True, key="jazz_refresh_btn"):
    refreshed_briefing, briefing_summary, creation_info = get_or_create_daily_briefing(limit=300, force_refresh=True)
    st.session_state["daily_briefing"] = refreshed_briefing
    st.rerun()

st.info("📧 Want daily log emails? Open AI Mentor and expand 'Daily Email Delivery'.")
st.page_link("pages/00_AI_Mentor.py", label="📧 Open Daily Email Settings", use_container_width=True)

st.caption(f"Learning Mode: **{learning_mode}**")

jump_col1, jump_col2, jump_col3, jump_col4 = st.columns(4)
with jump_col1:
    st.page_link("pages/01_Practice_Rooms.py", label="🎹 Practice Rooms")
with jump_col2:
    st.page_link("pages/05_Pitch_Analysis.py", label="🎤 Pitch Analysis")
with jump_col3:
    st.page_link("pages/00_AI_Mentor.py", label="😼 AI Mentor")
with jump_col4:
    if learning_mode == "Intermediate":
        st.page_link("pages/20_Progress.py", label="📊 Progress")
    else:
        st.page_link("pages/10_Tools.py", label="🧰 Learning Tools")

st.markdown("---")

st.title("🎹 Art of the Virtuoso")
st.write("Welcome. This home page is your simple dashboard.")
show_utilities_note()

last_saved_ts = get_last_practice_timestamp()
if last_saved_ts:
    try:
        last_saved_dt = datetime.fromisoformat(last_saved_ts)
        st.caption(f"Last saved practice: {last_saved_dt.strftime('%Y-%m-%d %H:%M UTC')}")
    except ValueError:
        st.caption(f"Last saved practice: {last_saved_ts}")
else:
    st.info("No saved practice yet. Start once and your progress will persist automatically.")
    st.page_link("pages/01_Practice_Rooms.py", label="▶ Start First Practice Session")

show_page_quickstart(
    title="First Session (2-5 minutes)",
    steps=[
        "Open Practice Rooms to start your daily session log, then choose Landmark or Random Note.",
        "Go to Pitch Analysis for a quick note-recognition skills check.",
        "Open Learning Tools for extra drills (Rhythm/Theory/Pitch Visualizer).",
        "Return to Progress to see streak, accuracy, and focus notes.",
    ],
    tip="If you are on mobile, open navigation from the menu (hamburger) icon.",
)

start_col1, start_col2, start_col3 = st.columns(3)
with start_col1:
    st.page_link("pages/01_Practice_Rooms.py", label="🚀 Start Practice Rooms")
with start_col2:
    st.page_link("pages/05_Pitch_Analysis.py", label="🎤 Open Pitch Analysis")
with start_col3:
    st.page_link("pages/00_AI_Mentor.py", label="😼 Ask AI Mentor")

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
    st.metric("🎯 Total Attempts", max(total_attempts, briefing_summary.get("attempts", 0)))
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
