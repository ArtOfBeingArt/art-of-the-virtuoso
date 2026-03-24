"""
Shared utilities for Art of the Virtuoso piano learning app.
Consolidates functions and constants used across all pages.
"""

import streamlit as st
import plotly.graph_objects as go
import os
import sqlite3
import csv
import io
from datetime import date
from datetime import datetime
from pathlib import Path
from google import genai
from google.genai import types

# --- GEMINI CLIENT SETUP ---
def get_gemini_client():
    """Initialize Gemini client if API key is available."""
    api_key = os.getenv('GEMINI_API_KEY')
    return genai.Client(api_key=api_key) if api_key else None

# --- PIANO COACH INSTRUCTIONS (Single Source of Truth) ---
PIANO_COACH_INSTRUCTIONS = """
You are the AI Mentor for 'Art of the Virtuoso'. 
You are speaking to Art, a 59-year-old retired promo producer and 'vibe coding' enthusiast.
Context: 
- Art is using a Pixel 10 at an 88-key piano.
- Prioritize haptic landmarks (feeling for 2 vs 3 black keys) over visual ones.
- Use Scientific Pitch Notation (e.g., C4 for Middle C).
- Always include a 'Musical Lingo of the Moment' definition.
- Tone down sycophantism; be an honest, grounded peer.
"""

UTILITIES_NOTE = "Need extra self-guided reps? Open Learning Tools from the sidebar/menu for Sound Check, Touch Lab, Rhythm Room, Theory Games, and Pitch Visualizer in one place."
PRACTICE_DB_NAME = "practice_logs.db"

# --- FLASH FEEDBACK CSS ---
FLASH_CSS = """
<style>
@keyframes flash-red {0%{background:red;}25%{background:transparent;}50%{background:red;}75%{background:transparent;}100%{background:red;}}
@keyframes flash-green {0%{background:green;}25%{background:transparent;}50%{background:green;}75%{background:transparent;}100%{background:green;}}
.flash-red{animation:flash-red 0.3s ease 0s 4; height: 40px;}
.flash-green{animation:flash-green 0.3s ease 0s 4; height: 40px;}
</style>
"""

# --- SHARED FUNCTIONS ---

def show_flash(color: str):
    """Display a flash animation for correct (green) or incorrect (red) feedback."""
    cls = 'green' if color == 'green' else 'red'
    st.markdown(FLASH_CSS + f"<div class='flash-{cls}'></div>", unsafe_allow_html=True)


def show_utilities_note(on_utilities_page: bool = False):
    """Show a consistent note about where to find self-guided practice tools."""
    if on_utilities_page:
        st.caption("Self-guided practice hub: Sound Check, Touch Lab, Rhythm Room, Theory Games, and Pitch Visualizer.")
    else:
        st.caption(f"💡 {UTILITIES_NOTE}")


def apply_mobile_practice_styles():
    """Apply lightweight mobile-first spacing and typography tweaks for practice pages."""
    st.markdown(
        """
        <style>
        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem !important;
                padding-left: 0.85rem !important;
                padding-right: 0.85rem !important;
                padding-bottom: 1.25rem !important;
            }

            h1 {
                font-size: 1.55rem !important;
                line-height: 1.25 !important;
                margin-bottom: 0.4rem !important;
            }

            h2 {
                font-size: 1.25rem !important;
                line-height: 1.3 !important;
                margin-top: 0.8rem !important;
            }

            div[data-testid="stMetricValue"] {
                font-size: 1.2rem !important;
            }

            div.stButton > button,
            div[data-testid="stPageLink-NavLink"] {
                min-height: 2.5rem !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def show_page_quickstart(
    title: str,
    steps: list[str],
    tip: str | None = None,
    expanded: bool | None = None,
    beginner_only: bool = False,
):
    """Show a compact first-time-user guide on a page."""
    mode = st.session_state.get("experience_mode", "Beginner")
    if beginner_only and mode != "Beginner":
        return

    if expanded is None:
        expanded = mode == "Beginner"

    with st.expander(f"🧭 {title}", expanded=expanded):
        for index, step in enumerate(steps, start=1):
            st.write(f"{index}. {step}")
        if tip:
            st.caption(f"Tip: {tip}")


def show_recommended_next(page_path: str, label: str, context: str | None = None):
    """Show a compact one-step next action at the end of a page."""
    st.divider()
    st.caption("Recommended next")
    if context:
        st.write(context)
    st.page_link(page_path, label=f"➡️ {label}")


def render_sidebar_navigation(current_page: str):
    """Render a custom sidebar/menu navigation with collapsible Practice sub-pages."""
    practice_root = ("pages/01_Practice_Rooms.py", "Practice Rooms")
    practice_children = [
        ("pages/02_Landmark_Drills.py", "↳ Landmark"),
        ("pages/03_Pentascales.py", "↳ Pentascales"),
        ("pages/04_Random_Note_Challenge.py", "↳ Random Note"),
        ("pages/05_Pitch_Analysis.py", "↳ Pitch Analysis"),
        ("pages/06_Fingering_Foundations.py", "↳ Fingering"),
    ]

    sidebar = st.sidebar
    sidebar.markdown("### Navigation")

    selected_mode = sidebar.radio(
        "Learning Mode",
        ["Beginner", "Intermediate"],
        key="experience_mode",
        horizontal=True,
    )
    saved_mode = get_app_setting("experience_mode", "Beginner")
    if selected_mode != saved_mode:
        set_app_setting("experience_mode", selected_mode)

    if selected_mode == "Beginner":
        sidebar.caption("Guidance is expanded by default.")
    else:
        sidebar.caption("Guidance is more compact.")

    sidebar.page_link("main.py", label="🏠 Home")
    sidebar.page_link("pages/00_AI_Mentor.py", label="😼 AI Mentor")
    sidebar.page_link(practice_root[0], label=f"🎹 {practice_root[1]}")

    practice_section_paths = {practice_root[0], *(path for path, _ in practice_children)}
    if current_page in practice_section_paths:
        for path, label in practice_children:
            sidebar.page_link(path, label=label)

    sidebar.page_link("pages/10_Tools.py", label="🧰 Learning Tools")
    sidebar.page_link("pages/20_Progress.py", label="📊 Progress")
    sidebar.page_link("pages/30_Songs.py", label="🎵 Songs")


def _practice_db_path() -> str:
    """Return absolute path to the local practice log database."""
    return str(Path(__file__).resolve().parent / PRACTICE_DB_NAME)


def init_app_settings_db():
    """Initialize lightweight key/value app settings storage."""
    conn = sqlite3.connect(_practice_db_path())
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def get_app_setting(key: str, default: str | None = None) -> str | None:
    """Read one app setting by key from SQLite."""
    init_app_settings_db()
    conn = sqlite3.connect(_practice_db_path())
    row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    if row and len(row) > 0:
        return row[0]
    return default


def set_app_setting(key: str, value: str):
    """Write one app setting by key to SQLite."""
    init_app_settings_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.execute(
        """
        INSERT INTO app_settings (key, value)
        VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )
    conn.commit()
    conn.close()


def init_practice_db():
    """Initialize persistent SQLite table for practice attempts."""
    conn = sqlite3.connect(_practice_db_path())
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS practice_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_utc TEXT NOT NULL,
            module TEXT NOT NULL,
            source TEXT NOT NULL,
            target_note TEXT,
            detected_note TEXT,
            is_correct INTEGER NOT NULL,
            feedback TEXT
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_practice_target ON practice_attempts(target_note)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_practice_timestamp ON practice_attempts(timestamp_utc)")
    conn.commit()
    conn.close()


def _calculate_current_streak(practice_days_desc: list[date]) -> int:
    """Calculate active streak from descending unique practice dates."""
    if not practice_days_desc:
        return 0

    today = date.today()
    latest_day = practice_days_desc[0]
    if (today - latest_day).days > 1:
        return 0

    streak = 1
    prev_day = latest_day
    for day in practice_days_desc[1:]:
        gap = (prev_day - day).days
        if gap == 1:
            streak += 1
            prev_day = day
        elif gap == 0:
            continue
        else:
            break
    return streak


def sync_session_metrics_from_db():
    """Sync session accuracy + streak metrics from persistent logs."""
    init_practice_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """
        SELECT
            target_note,
            SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct,
            SUM(CASE WHEN is_correct = 0 THEN 1 ELSE 0 END) AS incorrect
        FROM practice_attempts
        WHERE target_note IS NOT NULL AND TRIM(target_note) <> ''
        GROUP BY target_note
        """
    ).fetchall()

    accuracy = {
        row["target_note"]: {
            "correct": int(row["correct"] or 0),
            "incorrect": int(row["incorrect"] or 0),
        }
        for row in rows
    }
    st.session_state['accuracy'] = accuracy

    day_rows = conn.execute(
        """
        SELECT DISTINCT DATE(timestamp_utc) AS practice_day
        FROM practice_attempts
        ORDER BY practice_day DESC
        """
    ).fetchall()
    conn.close()

    practice_days = [date.fromisoformat(row["practice_day"]) for row in day_rows if row["practice_day"]]
    st.session_state['streak_count'] = _calculate_current_streak(practice_days)
    st.session_state['last_practice_date'] = practice_days[0] if practice_days else None


def log_practice_attempt(
    module: str,
    source: str,
    is_correct: bool,
    target_note: str | None = None,
    detected_note: str | None = None,
    feedback: str | None = None,
):
    """Persist one attempt and keep session metrics current."""
    init_practice_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.execute(
        """
        INSERT INTO practice_attempts (
            timestamp_utc, module, source, target_note, detected_note, is_correct, feedback
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.utcnow().replace(microsecond=0).isoformat(),
            module,
            source,
            target_note,
            detected_note,
            1 if is_correct else 0,
            feedback,
        ),
    )
    conn.commit()
    conn.close()
    sync_session_metrics_from_db()


def get_recent_attempts(limit: int = 25) -> list[dict]:
    """Return most recent practice attempts for display."""
    init_practice_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT timestamp_utc, module, source, target_note, detected_note, is_correct
        FROM practice_attempts
        ORDER BY timestamp_utc DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def export_attempts_csv() -> str:
    """Export all attempts as CSV text."""
    init_practice_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, timestamp_utc, module, source, target_note, detected_note, is_correct, feedback
        FROM practice_attempts
        ORDER BY timestamp_utc DESC
        """
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "timestamp_utc", "module", "source", "target_note", "detected_note", "is_correct", "feedback"])
    for row in rows:
        writer.writerow([
            row["id"],
            row["timestamp_utc"],
            row["module"],
            row["source"],
            row["target_note"],
            row["detected_note"],
            row["is_correct"],
            row["feedback"],
        ])
    return output.getvalue()


def reset_all_practice_data():
    """Clear persistent practice logs and reset session metrics."""
    init_practice_db()
    conn = sqlite3.connect(_practice_db_path())
    conn.execute("DELETE FROM practice_attempts")
    conn.commit()
    conn.close()

    st.session_state['accuracy'] = {}
    st.session_state['streak_count'] = 0
    st.session_state['last_practice_date'] = None


@st.dialog("🎹 Interactive Piano Reference", width="large")
def show_piano_map(show_target_highlight=False, target_key=None):
    """
    Display an interactive 88-key piano map with optional features.
    
    Args:
        show_target_highlight: If True, highlight the target_key in gold
        target_key: The note to highlight (e.g., "C4")
    """
    st.write("**Zoom/Pinch on your Pixel 10.** C4 (Gold) is Middle C.")
    
    # Toggles for fingers and landmarks
    col1, col2 = st.columns(2)
    with col1:
        show_fingers = st.checkbox(
            "Show Finger Numbers (1-5)", 
            value=st.session_state.get('show_fingers', False), 
            key="show_fingers_toggle"
        )
    with col2:
        show_landmarks = st.checkbox(
            "Show Landmark Labels (C, F, B)", 
            value=st.session_state.get('show_landmarks', False), 
            key="show_landmarks_toggle"
        )
    
    st.session_state['show_fingers'] = show_fingers
    st.session_state['show_landmarks'] = show_landmarks
    
    # Build 88-key array (A0 to C8)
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

    # Finger mapping for pentascale pattern
    finger_map = {'C': 1, 'D': 2, 'E': 3, 'F': 4, 'G': 5, 'A': 1, 'B': 2}
    landmark_letters = {'C', 'F', 'B'}
    
    # Optionally get deconstructed melody notes to highlight
    decon_notes = set(st.session_state.get('decon_melody', []))

    bar_colors = []
    hover_texts = []
    for lbl in white_labels:
        # Priority: target highlight > decon notes > heat map > default
        if show_target_highlight and lbl == target_key:
            color = '#FFD700'  # gold
        elif lbl in decon_notes:
            color = '#87CEEB'  # light blue (from Song Deconstructor)
        else:
            # Heat map logic based on accuracy entries
            stats = st.session_state['accuracy'].get(lbl, {'correct': 0, 'incorrect': 0})
            if stats['correct'] >= 3:
                color = 'lightgreen'
            elif stats['incorrect'] >= 2:
                color = 'salmon'
            elif lbl == "C4":
                color = '#FFD700'  # gold for Middle C
            else:
                color = 'white'
        
        bar_colors.append(color)
        
        # Build hover text
        display = lbl
        if lbl == "C4":
            display += " (Middle C)"
        if show_fingers:
            note_letter = lbl[0]
            display += f" [{finger_map.get(note_letter, '')}]"
        if show_landmarks and lbl[0] in landmark_letters:
            display += f" ({lbl[0]})"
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

    # Black Keys (Accidentals)
    black_keys = [k for k in piano_88 if "#" in k["note"]]
    black_x = []
    black_colors = []
    black_hover = []
    for bk in black_keys:
        try:
            w_idx = white_labels.index(f"{bk['note'][0]}{bk['octave']}")
            black_x.append(w_idx + 0.5)
            
            stats = st.session_state['accuracy'].get(f"{bk['note']}{bk['octave']}", {'correct': 0, 'incorrect': 0})
            if stats['correct'] >= 3:
                black_colors.append('darkgreen')
            elif stats['incorrect'] >= 2:
                black_colors.append('darkred')
            else:
                black_colors.append('black')
            
            hover = f"{bk['note']}{bk['octave']}\nCorrect: {stats['correct']} | Incorrect: {stats['incorrect']}"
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


def update_streak():
    """Update the practice streak if user practiced today."""
    today = date.today()
    last = st.session_state.get('last_practice_date')
    
    if last is None:
        # First practice ever
        st.session_state['streak_count'] = 1
        st.session_state['last_practice_date'] = today
    elif last == today:
        # Already practiced today
        pass
    elif (today - last).days == 1:
        # Practiced yesterday, continue streak
        st.session_state['streak_count'] += 1
        st.session_state['last_practice_date'] = today
    else:
        # Streak broken, reset
        st.session_state['streak_count'] = 1
        st.session_state['last_practice_date'] = today


def initialize_session_state():
    """Initialize all session state variables needed across the app."""
    # Experience mode
    if 'experience_mode' not in st.session_state:
        saved_mode = get_app_setting("experience_mode", "Beginner")
        st.session_state['experience_mode'] = saved_mode if saved_mode in {"Beginner", "Intermediate"} else "Beginner"

    # Accuracy tracking
    if 'accuracy' not in st.session_state:
        st.session_state['accuracy'] = {}
    
    # Practice streak
    if 'streak_count' not in st.session_state:
        st.session_state['streak_count'] = 0
    if 'last_practice_date' not in st.session_state:
        st.session_state['last_practice_date'] = None
    
    # UI toggles
    if 'show_fingers' not in st.session_state:
        st.session_state['show_fingers'] = (st.session_state.get('experience_mode') == "Beginner")
    if 'show_landmarks' not in st.session_state:
        st.session_state['show_landmarks'] = False
    
    # Drill state
    if 'target_key' not in st.session_state:
        st.session_state['target_key'] = None
    if 'current_drill' not in st.session_state:
        st.session_state['current_drill'] = None
    if 'wait_mode' not in st.session_state:
        st.session_state['wait_mode'] = False
    if 'wait_mode_active' not in st.session_state:
        st.session_state['wait_mode_active'] = False
    if 'consecutive_correct' not in st.session_state:
        st.session_state['consecutive_correct'] = 0
    
    # Pentascale state
    if 'pentascale_pattern' not in st.session_state:
        st.session_state['pentascale_pattern'] = None
    if 'pentascale_index' not in st.session_state:
        st.session_state['pentascale_index'] = 0
    
    # Jam Session (Phase 4)
    if 'jam_accuracy' not in st.session_state:
        st.session_state['jam_accuracy'] = 0
    if 'jam_layers' not in st.session_state:
        st.session_state['jam_layers'] = 0
    if 'jam_mood' not in st.session_state:
        st.session_state['jam_mood'] = 'Major'
    if 'jam_sequence' not in st.session_state:
        st.session_state['jam_sequence'] = []
    if 'jam_session_active' not in st.session_state:
        st.session_state['jam_session_active'] = False
    if 'landmark_progress' not in st.session_state:
        st.session_state['landmark_progress'] = 0
    
    # Song Deconstructor (Phase 5)
    if 'decon_melody' not in st.session_state:
        st.session_state['decon_melody'] = []
    if 'decon_response' not in st.session_state:
        st.session_state['decon_response'] = ""
    
    # Drill instructions
    if 'drill_instruction' not in st.session_state:
        st.session_state['drill_instruction'] = None
    
    # Tutor chat history
    if 'tutor_chat' not in st.session_state:
        st.session_state['tutor_chat'] = []

    # Sync persisted practice metrics
    sync_session_metrics_from_db()
