import streamlit as st
import plotly.graph_objects as go
from datetime import date, datetime, timedelta
from google import genai
from google.genai import types
import re

# Import shared utilities
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import (
    get_gemini_client,
    show_gemini_key_diagnostics,
    PIANO_COACH_INSTRUCTIONS,
    show_flash,
    show_utilities_note,
    initialize_session_state,
    log_practice_attempt,
    get_recent_attempts,
    export_attempts_csv,
    reset_all_practice_data,
    render_sidebar_navigation,
    show_page_quickstart,
    show_recommended_next,
)

st.set_page_config(page_title="Performance Tracker", page_icon="📊", layout="wide")

# Initialize Gemini client and session state
client = get_gemini_client()
initialize_session_state()
render_sidebar_navigation("pages/20_Progress.py")

# --- UPDATE PRACTICE STREAK (called from utils)---

# --- PAGE LAYOUT ---
st.title("📊 Progress")
st.write("Visual analytics of your keyboard mastery journey.")
show_utilities_note()
show_gemini_key_diagnostics()

show_page_quickstart(
    title="How to use Progress",
    steps=[
        "Check Teacher Summary for today's attempts and focus note.",
        "Use Keyboard Heat Map to spot mastered vs struggling keys.",
        "Use Practice Mode if you want quick assessed reps from this page.",
        "Download the CSV log for longer-term tracking.",
    ],
    tip="If your charts are empty, do a few reps in Practice Rooms first.",
)

# --- TEACHER SUMMARY ---
st.subheader("🧑‍🏫 Teacher Summary")
recent_for_summary = get_recent_attempts(limit=1000)
today = date.today()
today_attempts = []
for attempt in recent_for_summary:
    ts = attempt.get("timestamp_utc")
    if not ts:
        continue
    try:
        if datetime.fromisoformat(ts).date() == today:
            today_attempts.append(attempt)
    except ValueError:
        continue

today_total = len(today_attempts)
today_correct = sum(1 for row in today_attempts if int(row.get("is_correct", 0)) == 1)
today_accuracy = (today_correct / today_total * 100) if today_total else 0

accuracy_data = st.session_state['accuracy']
focus_note = "None"
if accuracy_data:
    ranked_focus = sorted(
        accuracy_data.items(),
        key=lambda item: (item[1].get('incorrect', 0), -(item[1].get('correct', 0))),
        reverse=True,
    )
    if ranked_focus and ranked_focus[0][1].get('incorrect', 0) > 0:
        focus_note = ranked_focus[0][0]

sum_col1, sum_col2, sum_col3 = st.columns(3)
with sum_col1:
    st.metric("Today's Attempts", today_total)
with sum_col2:
    st.metric("Today's Accuracy", f"{today_accuracy:.1f}%")
with sum_col3:
    st.metric("Current Focus Note", focus_note)

st.caption("Teacher view auto-updates from persistent practice logs.")

# 7-day attempts mini trend
st.write("**Last 7 Days: Attempts Trend**")
daily_counts = {
    (today - timedelta(days=offset)): 0
    for offset in range(6, -1, -1)
}
for attempt in recent_for_summary:
    ts = attempt.get("timestamp_utc")
    if not ts:
        continue
    try:
        day = datetime.fromisoformat(ts).date()
        if day in daily_counts:
            daily_counts[day] += 1
    except ValueError:
        continue

trend_data = {
    "Day": [d.strftime("%a") for d in daily_counts.keys()],
    "Attempts": list(daily_counts.values()),
}
st.line_chart(trend_data, x="Day", y="Attempts", height=180)

# Practice Streak Display
streak_col1, streak_col2, streak_col3 = st.columns([2, 1, 1])
with streak_col1:
    st.metric("🔥 Daily Practice Streak", f"{st.session_state['streak_count']} days")
with streak_col2:
    if st.button("Log Practice Today (Manual)", use_container_width=True):
        log_practice_attempt(
            module="Progress",
            source="manual_day_log",
            is_correct=True,
            feedback="Manual day log",
        )
        st.success("Practice logged!")
        st.rerun()
with streak_col3:
    if st.button("Reset All Progress", use_container_width=True):
        reset_all_practice_data()
        st.rerun()

st.divider()

# --- KEYBOARD HEAT MAP ---
st.header("🎹 Keyboard Heat Map")
st.write("Green = Mastered (3+ correct) • Red = Needs Work (2+ incorrect) • White = Neutral")

# Build 88-key array
notes_in_octave = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
full_keys = []
for octave in range(0, 9):
    for note in notes_in_octave:
        full_keys.append({"note": note, "octave": octave, "label": f"{note}{octave}"})

start_idx = next(i for i, k in enumerate(full_keys) if k["label"] == "A0")
end_idx = next(i for i, k in enumerate(full_keys) if k["label"] == "C8")
piano_88 = full_keys[start_idx : end_idx + 1]

fig = go.Figure()

# White Keys
white_keys = [k for k in piano_88 if "#" not in k["note"]]
white_labels = [k["label"] for k in white_keys]

# Landmark letters
landmark_letters = {'C', 'F', 'B'}

bar_colors = []
hover_texts = []
for lbl in white_labels:
    stats = st.session_state['accuracy'].get(lbl, {'correct': 0, 'incorrect': 0})
    
    # Color logic
    if stats['correct'] >= 3:
        color = 'lightgreen'
        status = "✅ Mastered"
    elif stats['incorrect'] >= 2:
        color = 'salmon'
        status = "❌ Needs Work"
    elif lbl == "C4":
        color = '#FFD700'
        status = "⭐ Middle C"
    else:
        color = 'white'
        status = "⚪ Neutral"
    
    bar_colors.append(color)
    
    # Hover text
    display = f"{lbl} - {status}"
    if lbl[0] in landmark_letters:
        display += f" [Landmark: {lbl[0]}]"
    display += f"\nCorrect: {stats['correct']} | Incorrect: {stats['incorrect']}"
    hover_texts.append(display)

fig.add_trace(go.Bar(
    x=white_labels,
    y=[1] * len(white_keys),
    marker_color=bar_colors,
    marker_line_color='black',
    marker_line_width=1,
    hoverinfo="text",
    text=hover_texts
))

# Black Keys
black_keys = [k for k in piano_88 if "#" in k["note"]]
black_x = []
black_colors = []
black_hover = []
for bk in black_keys:
    try:
        w_idx = white_labels.index(f"{bk['note'][0]}{bk['octave']}")
        black_x.append(w_idx + 0.5)
        lbl = f"{bk['note']}{bk['octave']}"
        stats = st.session_state['accuracy'].get(lbl, {'correct': 0, 'incorrect': 0})
        
        if stats['correct'] >= 3:
            black_colors.append('darkgreen')
        elif stats['incorrect'] >= 2:
            black_colors.append('darkred')
        else:
            black_colors.append('black')
        
        hover = f"{lbl}\nCorrect: {stats['correct']} | Incorrect: {stats['incorrect']}"
        black_hover.append(hover)
    except ValueError:
        continue

fig.add_trace(go.Scatter(
    x=black_x, y=[0.65] * len(black_x),
    mode="markers",
    marker=dict(color=black_colors, symbol='square', size=20),
    hoverinfo="text",
    text=black_hover
))

fig.update_layout(
    showlegend=False,
    plot_bgcolor='rgba(0,0,0,0)',
    xaxis=dict(showgrid=False, zeroline=False, tickangle=-90, range=[-0.5, 51.5]),
    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 1.1], fixedrange=True),
    height=400,
    margin=dict(l=10, r=10, t=10, b=10),
    dragmode='pan'
)

st.plotly_chart(fig, use_container_width=True, config={'scrollZoom': True, 'displayModeBar': False})

st.divider()

# --- DETAILED STATISTICS ---
st.header("📈 Detailed Statistics")

# Calculate stats
accuracy_data = st.session_state['accuracy']
if accuracy_data:
    total_correct = sum(v['correct'] for v in accuracy_data.values())
    total_incorrect = sum(v['incorrect'] for v in accuracy_data.values())
    total_attempts = total_correct + total_incorrect
    
    mastered_keys = [k for k, v in accuracy_data.items() if v['correct'] >= 3]
    struggling_keys = [k for k, v in accuracy_data.items() if v['incorrect'] >= 2]
    
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    with stat_col1:
        st.metric("Total Attempts", total_attempts)
    with stat_col2:
        if total_attempts > 0:
            accuracy_pct = (total_correct / total_attempts) * 100
            st.metric("Overall Accuracy", f"{accuracy_pct:.1f}%")
        else:
            st.metric("Overall Accuracy", "N/A")
    with stat_col3:
        st.metric("Keys Mastered", len(mastered_keys))
    
    st.divider()
    
    # Mastered keys
    if mastered_keys:
        st.subheader("✅ Mastered Keys")
        st.success(", ".join(mastered_keys))
    
    # Struggling keys
    if struggling_keys:
        st.subheader("🎯 Practice Focus")
        st.warning(", ".join(struggling_keys))
    
    # Top 10 most practiced
    st.subheader("🔥 Most Practiced Keys")
    sorted_keys = sorted(
        accuracy_data.items(),
        key=lambda x: x[1]['correct'] + x[1]['incorrect'],
        reverse=True
    )[:10]
    
    for key, stats in sorted_keys:
        total = stats['correct'] + stats['incorrect']
        st.write(f"**{key}**: {total} attempts ({stats['correct']} correct, {stats['incorrect']} incorrect)")
else:
    st.info("No practice data yet. Start drilling in Practice Rooms!")

st.divider()

# --- LANDMARK MASTERY ---
st.header("⭐ Landmark Mastery")
st.write("Track your progress on the essential tactile anchors.")

landmarks = {
    "C (All Octaves)": [f"C{i}" for i in range(9)],
    "F (All Octaves)": [f"F{i}" for i in range(9)],
    "B (All Octaves)": [f"B{i}" for i in range(9)],
    "Middle C (C4)": ["C4"]
}

for landmark_name, keys in landmarks.items():
    correct = 0
    incorrect = 0
    for key in keys:
        if key in [k['label'] for k in piano_88]:
            stats = st.session_state['accuracy'].get(key, {'correct': 0, 'incorrect': 0})
            correct += stats['correct']
            incorrect += stats['incorrect']
    
    total = correct + incorrect
    if total > 0:
        accuracy = (correct / total) * 100
        st.metric(landmark_name, f"{accuracy:.0f}% accuracy", f"{correct}/{total} correct")
    else:
        st.metric(landmark_name, "No data", "0/0 attempts")

st.divider()

# --- AUTOMATED PRACTICE MODE (Teacher evaluates) ---
st.header("🎤 Practice Mode")
st.write("**Be the student:** Record yourself playing a note. The app will automatically judge and log your result.")

prac_col1, prac_col2 = st.columns([2, 1])

with prac_col1:
    prac_key = st.selectbox("🎹 Select a key to practice:", [
        "C4", "C#4", "D4", "D#4", "E4", "F4", "F#4", "G4", "G#4", "A4", "A#4", "B4",
        "C5", "F3", "B3", "C3", "F5", "B5"
    ], help="Start with landmark notes: C, F, B")

with prac_col2:
    st.write("")  # Spacer
    st.write("")  # Spacer
    show_mode = st.checkbox("Show piano map", value=False)

if show_mode:
    st.info("🎹 Refer to the keyboard heat map above to locate your target note.")

# Record audio
audio_rec = st.audio_input("🎵 Record yourself playing the note")

if audio_rec:
    if st.button("✨ Evaluate (Teacher Mode)", use_container_width=True, type="primary"):
        with st.spinner("Listening to your performance..."):
            try:
                prompt = f"Listen to this audio and tell me: (1) What pitch/note do you hear in scientific notation (e.g., C4, F#3)? (2) Does it match the target note {prac_key}?"
                
                if client:
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                        contents=[
                            prompt,
                            types.Part.from_bytes(
                                data=audio_rec.read(),
                                mime_type="audio/wav"
                            )
                        ]
                    )
                    feedback = response.text
                    
                    # Parse the recognized note
                    match = re.search(r"([A-G][#b]?\d)", feedback)
                    if match:
                        recognized = match.group(1)
                        
                        # Auto-judge
                        is_correct = (recognized == prac_key)
                        log_practice_attempt(
                            module="Progress",
                            source="teacher_mode",
                            is_correct=is_correct,
                            target_note=prac_key,
                            detected_note=recognized,
                            feedback=feedback,
                        )
                        
                        if is_correct:
                            st.session_state['consecutive_correct'] += 1
                            show_flash('green')
                            st.success(f"✅ **CORRECT!** You played {recognized}")
                            st.balloons()
                        else:
                            st.session_state['consecutive_correct'] = 0
                            show_flash('red')
                            st.error(f"❌ **Not quite.** Expected {prac_key}, heard {recognized}. Try again!")
                        
                        st.divider()
                        st.write(f"**AI Feedback:**\n{feedback}")
                    else:
                        st.warning("Could not recognize a note in the audio. Make sure you're playing clearly.")
                else:
                    st.error("API key not configured. Ask your instructor to set GEMINI_API_KEY.")
            except Exception as e:
                st.error(f"Analysis failed: {e}")

st.divider()

# --- MANUAL LOG ENTRY (Fallback for review) ---
st.header("✍️ Manual Log Entry (Optional)")
st.write("Use this as a fallback if you want to manually review and log results.")

log_col1, log_col2, log_col3 = st.columns(3)
with log_col1:
    key_input = st.text_input("Enter key (e.g., C4, F#3):")
with log_col2:
    result = st.radio("Result:", ["Correct", "Incorrect"], horizontal=True)
with log_col3:
    st.write("")  # Spacer
    st.write("")  # Spacer
    if st.button("Log Entry", use_container_width=True):
        if key_input:
            is_correct = (result == "Correct")
            detected = key_input if is_correct else None
            log_practice_attempt(
                module="Progress",
                source="manual_log_entry",
                is_correct=is_correct,
                target_note=key_input,
                detected_note=detected,
                feedback=f"Manual entry: {result}",
            )
            if result == "Correct":
                st.success(f"✅ Logged correct for {key_input}")
            else:
                st.error(f"❌ Logged incorrect for {key_input}")
            st.rerun()
        else:
            st.warning("Please enter a key name.")

st.divider()

# --- RECENT ATTEMPTS ---
st.header("🧾 Recent Attempts")
recent_attempts = get_recent_attempts(limit=25)
if recent_attempts:
    st.dataframe(recent_attempts, use_container_width=True, hide_index=True)
else:
    st.info("No attempts logged yet.")

st.download_button(
    "⬇️ Download Full Practice Log (CSV)",
    data=export_attempts_csv(),
    file_name="practice_log_export.csv",
    mime="text/csv",
    use_container_width=True,
)

show_recommended_next(
    page_path="pages/01_Practice_Rooms.py",
    label="Start another Practice Rooms cycle",
)
