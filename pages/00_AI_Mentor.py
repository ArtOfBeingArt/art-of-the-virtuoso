import csv
from pathlib import Path
from collections import Counter

import streamlit as st
from google.genai import types

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    get_gemini_client,
    initialize_session_state,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_page_quickstart,
    get_recent_attempts,
)

st.set_page_config(page_title="AI Mentor", page_icon="😼", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/00_AI_Mentor.py")
apply_mobile_practice_styles()
client = get_gemini_client()

APP_ROOT = Path(__file__).resolve().parent.parent
PRACTICE_LOG_PATH = APP_ROOT / "practice_log.csv"
CSV_FIELDS = [
    "timestamp_utc",
    "module",
    "source",
    "target_note",
    "detected_note",
    "is_correct",
    "feedback",
]

JAZZ_CAT_PERSONA = """
You are 'Jazz Cat' — a laid-back, encouraging AI music teacher.
Voice: calm, concise, supportive, groove-oriented.
Goal: tell the student exactly what to practice next based on recent progress.
Style rules:
- Keep it practical and specific.
- Give a short Daily Briefing with 3 sections: Wins, Focus, Next 10 Minutes.
- In Next 10 Minutes, provide numbered steps with exact pages to open.
- Include one short vibe-based encouragement line.
"""


def ensure_practice_log_csv() -> tuple[bool, str]:
    """Ensure practice_log.csv exists; seed from existing DB history if possible."""
    if PRACTICE_LOG_PATH.exists():
        return False, ""

    seeded_rows = 0
    recent = get_recent_attempts(limit=5000)
    with PRACTICE_LOG_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in reversed(recent):
            writer.writerow(
                {
                    "timestamp_utc": row.get("timestamp_utc", ""),
                    "module": row.get("module", ""),
                    "source": row.get("source", ""),
                    "target_note": row.get("target_note", ""),
                    "detected_note": row.get("detected_note", ""),
                    "is_correct": row.get("is_correct", ""),
                    "feedback": "",
                }
            )
            seeded_rows += 1

    if seeded_rows > 0:
        return True, f"Created practice_log.csv and seeded {seeded_rows} rows from your existing history."
    return True, "Created empty practice_log.csv with headers."


def load_practice_rows(limit: int = 300) -> list[dict]:
    if not PRACTICE_LOG_PATH.exists():
        return []

    with PRACTICE_LOG_PATH.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = [row for row in reader]

    return rows[-limit:] if len(rows) > limit else rows


def build_summary(rows: list[dict]) -> dict:
    if not rows:
        return {
            "attempts": 0,
            "accuracy_pct": 0.0,
            "top_focus": [],
            "top_wins": [],
            "recent_modules": [],
        }

    attempts = len(rows)
    correct = 0
    note_stats = {}
    module_counter = Counter()

    for row in rows:
        module_counter[row.get("module", "Unknown")] += 1
        target = (row.get("target_note") or "").strip()
        if target:
            note_stats.setdefault(target, {"correct": 0, "incorrect": 0})

        raw_correct = str(row.get("is_correct", "0")).strip().lower()
        is_correct = raw_correct in {"1", "true", "yes"}
        if is_correct:
            correct += 1
            if target:
                note_stats[target]["correct"] += 1
        else:
            if target:
                note_stats[target]["incorrect"] += 1

    accuracy_pct = round((correct / attempts) * 100, 1) if attempts else 0.0

    focus_ranked = sorted(
        note_stats.items(),
        key=lambda item: (item[1]["incorrect"], -item[1]["correct"]),
        reverse=True,
    )
    win_ranked = sorted(
        note_stats.items(),
        key=lambda item: (item[1]["correct"], -item[1]["incorrect"]),
        reverse=True,
    )

    top_focus = [n for n, s in focus_ranked if s["incorrect"] > 0][:5]
    top_wins = [n for n, s in win_ranked if s["correct"] > 0][:5]

    return {
        "attempts": attempts,
        "accuracy_pct": accuracy_pct,
        "top_focus": top_focus,
        "top_wins": top_wins,
        "recent_modules": [m for m, _ in module_counter.most_common(4)],
    }


def fallback_next_ten(mode: str) -> str:
    if mode == "Intermediate":
        return (
            "1) Open Practice Rooms → Pentascales for 3 minutes (clean tempo, no tension).\n"
            "2) Open Pitch Analysis for 4 minutes of note-recognition + sing-then-play reps.\n"
            "3) Open Learning Tools → Rhythm Room or Pitch Visualizer for 3 minutes to tighten timing/intonation."
        )

    return (
        "1) Open Practice Rooms → Landmark Drills for 3 minutes.\n"
        "2) Open Pitch Analysis and run note-recognition checks for 4 minutes.\n"
        "3) Open Learning Tools → Pitch Visualizer for 3 minutes and compare target vs detected notes."
    )


def fallback_briefing(summary: dict, mode: str) -> str:
    attempts = summary["attempts"]
    acc = summary["accuracy_pct"]
    focus = ", ".join(summary["top_focus"][:3]) or "C4, F4, B4"
    wins = ", ".join(summary["top_wins"][:3]) or "steady effort"
    next_ten = fallback_next_ten(mode)

    return (
        "**Wins**\n"
        f"- Logged {attempts} recent reps with ~{acc}% accuracy.\n"
        f"- Stronger notes lately: {wins}.\n\n"
        "**Focus**\n"
        f"- Priority notes right now: {focus}.\n\n"
        "**Next 10 Minutes**\n"
        f"{next_ten}\n\n"
        "Stay relaxed and keep the groove — small clean reps build real skill. 😼"
    )


def generate_daily_briefing(summary: dict, mode: str) -> str:
    if not client:
        return fallback_briefing(summary, mode)

    mode_instruction = (
        "Beginner mode: keep language simple, reduce cognitive load, and emphasize landmarks/fingering fundamentals."
        if mode == "Beginner"
        else "Intermediate mode: keep concise but push precision, timing control, and consistency goals."
    )

    prompt = (
        "Create today's Daily Briefing from this learner summary:\n"
        f"- learning_mode: {mode}\n"
        f"- attempts: {summary['attempts']}\n"
        f"- accuracy_pct: {summary['accuracy_pct']}\n"
        f"- top_focus_notes: {summary['top_focus']}\n"
        f"- top_win_notes: {summary['top_wins']}\n"
        f"- recent_modules: {summary['recent_modules']}\n"
        f"- mode_instruction: {mode_instruction}\n"
        "Use markdown bullets and keep it concise for phone reading."
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(system_instruction=JAZZ_CAT_PERSONA),
            contents=[prompt],
        )
        return response.text
    except Exception as exc:
        st.warning(f"AI briefing fallback used ({exc}).")
        return fallback_briefing(summary, mode)


created, message = ensure_practice_log_csv()
rows = load_practice_rows(limit=300)
summary = build_summary(rows)
learning_mode = st.session_state.get("experience_mode", "Beginner")

st.title("😼 AI Mentor")
st.write("Daily Briefing from your recent practice history.")
st.caption(f"Learning Mode: **{learning_mode}**")

show_page_quickstart(
    title="How to use AI Mentor",
    steps=[
        "Tap Generate Daily Briefing.",
        "Follow the Next 10 Minutes plan exactly.",
        "Jump to practice pages using the quick buttons below.",
    ],
    tip="Best results come after you log a few reps first.",
)

if created and message:
    st.info(message)

metric_col1, metric_col2, metric_col3 = st.columns(3)
with metric_col1:
    st.metric("Recent Attempts", summary["attempts"])
with metric_col2:
    st.metric("Accuracy", f"{summary['accuracy_pct']}%")
with metric_col3:
    st.metric("Focus Notes", len(summary["top_focus"]))

if st.button("✨ Generate Daily Briefing", use_container_width=True, type="primary"):
    briefing = generate_daily_briefing(summary, learning_mode)
    st.session_state["daily_briefing"] = briefing

if st.session_state.get("daily_briefing"):
    st.markdown("### Daily Briefing")
    st.markdown(st.session_state["daily_briefing"])

st.divider()
st.subheader("Jump to Practice")

if st.button("🎹 Open 01_Haptic_Lessons (Practice Rooms)", use_container_width=True):
    st.switch_page("pages/01_Practice_Rooms.py")
if st.button("🧰 Open 10_Studio_Tools (Learning Tools)", use_container_width=True):
    st.switch_page("pages/10_Tools.py")
if st.button("📊 Open 20_Performance_Tracker (Progress)", use_container_width=True):
    st.switch_page("pages/20_Progress.py")

st.caption(f"Practice log file: {PRACTICE_LOG_PATH}")
