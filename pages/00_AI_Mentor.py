from pathlib import Path

import streamlit as st

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    show_gemini_key_diagnostics,
    initialize_session_state,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_page_quickstart,
    get_or_create_daily_briefing,
    get_recent_attempts,
    get_total_attempt_count,
    get_today_attempt_count,
    get_app_setting,
    set_app_setting,
    is_progress_email_configured,
    send_progress_email_now,
)

st.set_page_config(page_title="AI Mentor", page_icon="😼", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/00_AI_Mentor.py")
apply_mobile_practice_styles()
learning_mode = st.session_state.get("experience_mode", "Beginner")
briefing, summary, creation_info = get_or_create_daily_briefing(limit=300)

st.title("😼 AI Mentor")
st.write("Daily Briefing from your recent practice history.")
st.caption(f"Learning Mode: **{learning_mode}**")
show_gemini_key_diagnostics()

show_page_quickstart(
    title="How to use AI Mentor",
    steps=[
        "Tap Generate Daily Briefing.",
        "Follow the Next 10 Minutes plan exactly.",
        "Jump to practice pages using the quick buttons below.",
    ],
    tip="Best results come after you log a few reps first.",
)

metric_col1, metric_col2, metric_col3 = st.columns(3)
with metric_col1:
    st.metric("Recent Attempts", summary["attempts"])
with metric_col2:
    st.metric("Accuracy", f"{summary['accuracy_pct']}%")
with metric_col3:
    st.metric("Focus Notes", len(summary["top_focus"]))

if st.button("✨ Generate Daily Briefing", use_container_width=True, type="primary"):
    refreshed_briefing, summary, creation_info = get_or_create_daily_briefing(limit=300, force_refresh=True)
    st.session_state["daily_briefing"] = refreshed_briefing
    st.rerun()

if creation_info[0] and creation_info[1]:
    st.caption(creation_info[1])

st.markdown("### Daily Briefing")
st.markdown(st.session_state.get("daily_briefing") or briefing)

with st.expander("🧾 Last 10 Logged Events"):
    metric_col1, metric_col2 = st.columns(2)
    with metric_col1:
        st.metric("Total Lifetime Logged Events", get_total_attempt_count())
    with metric_col2:
        st.metric("Logged Today (UTC)", get_today_attempt_count())
    recent_attempts = get_recent_attempts(limit=10)
    if not recent_attempts:
        st.caption("No logged events yet. Start a drill and return here.")
    else:
        table_rows = []
        for row in recent_attempts:
            raw_correct = str(row.get("is_correct", "0")).strip().lower()
            status = "✅" if raw_correct in {"1", "true", "yes"} else "❌"
            table_rows.append(
                {
                    "timestamp_utc": row.get("timestamp_utc", ""),
                    "module": row.get("module", ""),
                    "source": row.get("source", ""),
                    "target": row.get("target_note", ""),
                    "detected": row.get("detected_note", ""),
                    "result": status,
                }
            )
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

    st.subheader("📧 Daily Email")
    st.caption("Open the panel below to enable automatic morning emails of your progress log.")

with st.expander("📧 Daily Email Delivery"):
    smtp_ok, smtp_msg = is_progress_email_configured()
    if smtp_ok:
        st.success(smtp_msg)
    else:
        st.warning(smtp_msg)
        st.caption("Set SMTP env vars or streamlit secrets before enabling daily delivery.")

    saved_recipient = get_app_setting("daily_email_recipient", "") or ""
    saved_enabled = get_app_setting("daily_email_enabled", "0") == "1"
    saved_hour = get_app_setting("daily_email_hour_utc", "12") or "12"

    recipient = st.text_input("Recipient email", value=saved_recipient, key="mentor_email_recipient")
    enabled = st.toggle("Enable daily morning email", value=saved_enabled, key="mentor_email_enabled")
    send_hour_utc = st.number_input(
        "Send hour (UTC, 0-23)",
        min_value=0,
        max_value=23,
        value=int(saved_hour) if str(saved_hour).isdigit() else 12,
        step=1,
        key="mentor_email_hour_utc",
    )

    save_col1, save_col2 = st.columns(2)
    with save_col1:
        if st.button("💾 Save Email Settings", use_container_width=True):
            set_app_setting("daily_email_recipient", recipient.strip())
            set_app_setting("daily_email_enabled", "1" if enabled else "0")
            set_app_setting("daily_email_hour_utc", str(int(send_hour_utc)))
            st.success("Email settings saved.")
    with save_col2:
        if st.button("📤 Send Test Email Now", use_container_width=True):
            ok, message = send_progress_email_now(recipient.strip())
            if ok:
                st.success(message)
            else:
                st.error(message)

    last_sent = get_app_setting("daily_email_last_sent_date", "Never") or "Never"
    last_result = get_app_setting("daily_email_last_result", "No sends attempted yet.") or "No sends attempted yet."
    st.caption(f"Last sent date (UTC): {last_sent}")
    st.caption(f"Last send result: {last_result}")

st.divider()
st.subheader("Jump to Practice")

beginner_jump_buttons = [
    ("🎹 Open 01_Haptic_Lessons (Practice Rooms)", "pages/01_Practice_Rooms.py"),
    ("🧰 Open 10_Studio_Tools (Learning Tools)", "pages/10_Tools.py"),
    ("📊 Open 20_Performance_Tracker (Progress)", "pages/20_Progress.py"),
]
intermediate_jump_buttons = [
    ("🎹 Open 01_Haptic_Lessons (Practice Rooms)", "pages/01_Practice_Rooms.py"),
    ("📊 Open 20_Performance_Tracker (Progress)", "pages/20_Progress.py"),
    ("🧰 Open 10_Studio_Tools (Learning Tools)", "pages/10_Tools.py"),
]

jump_buttons = intermediate_jump_buttons if learning_mode == "Intermediate" else beginner_jump_buttons

for label, target_page in jump_buttons:
    if st.button(label, use_container_width=True):
        st.switch_page(target_page)
