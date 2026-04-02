import re
import streamlit as st
from google.genai import types
import plotly.graph_objects as go

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    get_gemini_client,
    show_gemini_key_diagnostics,
    PIANO_COACH_INSTRUCTIONS,
    show_flash,
    initialize_session_state,
    log_practice_attempt,
    render_sidebar_navigation,
    apply_mobile_practice_styles,
    show_page_quickstart,
    show_recommended_next,
)

st.set_page_config(page_title="Pitch Analysis", page_icon="🎤", layout="wide")
initialize_session_state()
render_sidebar_navigation("pages/05_Pitch_Analysis.py")
apply_mobile_practice_styles()
client = get_gemini_client()

st.title("🎤 Pitch Analysis")
st.write("Use Pitch Check, Sing Then Play, and Touch Lab in one room.")
show_gemini_key_diagnostics()

show_page_quickstart(
    title="How to use Pitch Analysis",
    steps=[
        "Set a target note in Practice Rooms (or Random Note Challenge).",
        "Use Part 1: Pitch Check to run a note-recognition skills check.",
        "Use Part 2: Sing Then Play to train ear-to-hand connection.",
        "Use Touch Lab for chord-shape reinforcement.",
    ],
    tip="If there is no target note yet, generate one first from Practice Rooms.",
)

NOTE_INDEX = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
    "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}


def note_to_value(note: str | None):
    if not note or len(note) < 2:
        return None
    match = re.fullmatch(r"([A-G][#b]?)(\d)", note)
    if not match:
        return None
    name, octave = match.group(1), int(match.group(2))
    if name not in NOTE_INDEX:
        return None
    return octave * 12 + NOTE_INDEX[name]


def _extract_cents_from_text(text: str) -> float | None:
    """Extract cents from model text if present (supports +/- forms)."""
    patterns = [
        r"([+-]?\d+(?:\.\d+)?)\s*cents?",
        r"cents?\s*[:=]\s*([+-]?\d+(?:\.\d+)?)",
        r"([+-]?\d+(?:\.\d+)?)\s*c",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
    return None


def _compute_cents_offset(target_note: str | None, detected_note: str | None, response_text: str | None = None) -> float | None:
    """Compute detected-minus-target cents; prefer model-reported value when available."""
    if response_text:
        parsed = _extract_cents_from_text(response_text)
        if parsed is not None:
            return parsed

    target_val = note_to_value(target_note)
    detected_val = note_to_value(detected_note)
    if target_val is None or detected_val is None:
        return None
    return float((detected_val - target_val) * 100)


def _tuner_direction(cents: float | None) -> tuple[str, str]:
    """Return (label, arrow) guidance for pitch correction."""
    if cents is None:
        return "Waiting for pitch data", "-"
    if cents <= -5:
        return "Higher", "↑"
    if cents >= 5:
        return "Lower", "↓"
    return "In Tune", "✓"


def render_sticky_mini_tuner(target_note: str | None, detected_note: str | None, cents: float | None):
    """Render a sticky, mobile-first mini tuner strip that remains visible while scrolling."""
    direction_label, direction_arrow = _tuner_direction(cents)
    has_data = target_note is not None and detected_note is not None and cents is not None
    clamped_cents = max(-50.0, min(50.0, float(cents))) if cents is not None else 0.0
    needle_percent = ((clamped_cents + 50.0) / 100.0) * 100.0

    in_tune_now = bool(cents is not None and abs(cents) <= 5)
    was_in_tune = bool(st.session_state.get("mini_tuner_prev_in_tune", False))
    pulse_lock = in_tune_now and not was_in_tune
    st.session_state["mini_tuner_prev_in_tune"] = in_tune_now

    note_line = f"{target_note} -> {detected_note}" if has_data else "Waiting for target + detected note"
    cents_line = f"{cents:+.1f} cents" if cents is not None else "-- cents"
    card_class = "mini-tuner-card pulse-lock" if pulse_lock else "mini-tuner-card"

    st.markdown(
        f"""
        <style>
        @keyframes lock-green {{
            0% {{
                background: #040916;
                box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
            }}
            45% {{
                background: #052e1a;
                box-shadow: 0 0 0 2px #22c55e inset, 0 0 16px rgba(34, 197, 94, 0.7);
            }}
            100% {{
                background: #040916;
                box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
            }}
        }}

        .mini-tuner-wrap {{
            position: sticky;
            top: 0;
            z-index: 1000;
            margin-top: 0.25rem;
            margin-bottom: 0.75rem;
        }}

        .mini-tuner-card {{
            background: #040916;
            border: 2px solid #1f2937;
            border-radius: 12px;
            padding: 10px 12px;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
        }}

        .mini-tuner-card.pulse-lock {{
            animation: lock-green 0.4s ease;
            border-color: #22c55e;
        }}

        .mini-tuner-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            color: #f8fafc;
            margin-bottom: 8px;
            font-weight: 700;
        }}

        .mini-tuner-title {{
            font-size: 0.95rem;
            letter-spacing: 0.2px;
        }}

        .mini-tuner-direction {{
            font-size: 1.05rem;
            white-space: nowrap;
        }}

        .mini-tuner-gauge {{
            position: relative;
            height: 14px;
            border-radius: 999px;
            overflow: hidden;
            background: linear-gradient(90deg, #b91c1c 0%, #f59e0b 25%, #16a34a 50%, #f59e0b 75%, #b91c1c 100%);
            border: 1px solid #374151;
        }}

        .mini-tuner-center {{
            position: absolute;
            left: calc(50% - 1px);
            top: -3px;
            width: 2px;
            height: 20px;
            background: #f8fafc;
            opacity: 0.95;
        }}

        .mini-tuner-needle {{
            position: absolute;
            left: calc({needle_percent:.2f}% - 2px);
            top: -4px;
            width: 4px;
            height: 22px;
            border-radius: 3px;
            background: #111827;
            border: 1px solid #f8fafc;
            box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.35);
        }}

        .mini-tuner-meta {{
            margin-top: 8px;
            color: #d1d5db;
            font-size: 0.8rem;
            display: flex;
            justify-content: space-between;
            gap: 8px;
            flex-wrap: wrap;
        }}

        @media (min-width: 769px) {{
            .mini-tuner-wrap {{
                position: static;
            }}
        }}
        </style>

        <div class="mini-tuner-wrap">
            <div class="{card_class}">
                <div class="mini-tuner-top">
                    <div class="mini-tuner-title">Clip-On Tuner</div>
                    <div class="mini-tuner-direction">{direction_arrow} {direction_label}</div>
                </div>
                <div class="mini-tuner-gauge">
                    <div class="mini-tuner-center"></div>
                    <div class="mini-tuner-needle"></div>
                </div>
                <div class="mini-tuner-meta">
                    <span>{note_line}</span>
                    <span>{cents_line}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_headstock_tuner(target_note: str | None, detected_note: str | None, cents: float | None):
    """Render a clip-on-style tuner gauge with high-contrast mobile-first visuals."""
    st.subheader("🎛️ Headstock Tuner")
    st.caption("Red = far off, Yellow = close, Green = in tune. Center your note at 0 cents.")

    if target_note is None or detected_note is None or cents is None:
        st.info("Play or sing a note to populate tuner data.")
        return

    clamped_cents = max(-50.0, min(50.0, float(cents)))
    direction_label, direction_arrow = _tuner_direction(cents)

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=clamped_cents,
            number={"suffix": " cents", "font": {"size": 34, "color": "#F8FAFC"}},
            gauge={
                "shape": "angular",
                "axis": {"range": [-50, 50], "tickcolor": "#E5E7EB", "tickwidth": 2},
                "bar": {"color": "#111827", "thickness": 0.25},
                "steps": [
                    {"range": [-50, -20], "color": "#B91C1C"},
                    {"range": [-20, -5], "color": "#F59E0B"},
                    {"range": [-5, 5], "color": "#16A34A"},
                    {"range": [5, 20], "color": "#F59E0B"},
                    {"range": [20, 50], "color": "#B91C1C"},
                ],
                "threshold": {
                    "line": {"color": "#F8FAFC", "width": 4},
                    "thickness": 0.85,
                    "value": clamped_cents,
                },
            },
            title={"text": f"{target_note} target / {detected_note} detected", "font": {"size": 20, "color": "#E5E7EB"}},
        )
    )

    fig.update_layout(
        height=330,
        margin=dict(l=8, r=8, t=48, b=6),
        paper_bgcolor="#0B1020",
        font={"color": "#E5E7EB"},
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown(
        f"""
        <div style="
            background: #0B1020;
            border: 2px solid #1F2937;
            border-radius: 14px;
            padding: 14px;
            text-align: center;
            margin-top: 8px;
            margin-bottom: 6px;
        ">
            <div style="font-size: 56px; line-height: 1; color: #F8FAFC;">{direction_arrow}</div>
            <div style="font-size: 26px; font-weight: 700; color: #F8FAFC; letter-spacing: 0.5px;">{direction_label}</div>
            <div style="font-size: 14px; color: #D1D5DB; margin-top: 6px;">{cents:+.1f} cents from target</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pitch_analyzer(target_note: str | None, detected_note: str | None):
    target_val = note_to_value(target_note)
    detected_val = note_to_value(detected_note)

    if target_val is None and detected_val is None:
        st.caption("Pitch graph appears after a target or detected note is available.")
        return

    values = [v for v in [target_val, detected_val] if v is not None]
    y_min, y_max = min(values) - 2, max(values) + 2
    fig = go.Figure()

    if target_val is not None:
        fig.add_trace(go.Scatter(
            x=["Target"],
            y=[target_val],
            mode="markers+text",
            marker=dict(size=18),
            text=[target_note],
            textposition="top center",
            name="Target",
        ))

    if detected_val is not None:
        fig.add_trace(go.Scatter(
            x=["Detected"],
            y=[detected_val],
            mode="markers+text",
            marker=dict(size=18),
            text=[detected_note],
            textposition="top center",
            name="Detected",
        ))

    fig.update_layout(
        height=320,
        margin=dict(l=20, r=20, t=20, b=20),
        yaxis_title="Semitone scale",
        yaxis=dict(range=[y_min, y_max]),
        xaxis_title="",
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)

target = st.session_state.get('target_key')
render_sticky_mini_tuner(
    st.session_state.get('target_key'),
    st.session_state.get('last_detected_note'),
    st.session_state.get('last_pitch_cents'),
)

if target:
    st.success(f"Current target note: **{target}**")
else:
    st.info("No active target note. Generate one in Random Note Challenge or start a drill room.")

st.divider()

render_headstock_tuner(
    st.session_state.get('target_key'),
    st.session_state.get('last_detected_note'),
    st.session_state.get('last_pitch_cents'),
)

st.divider()

st.header("📈 Visual Pitch Analyzer")
st.caption("Visual compare of your target note and latest detected note.")
render_pitch_analyzer(
    st.session_state.get('target_key'),
    st.session_state.get('last_detected_note')
)

st.divider()

st.header("🎤 Part 1: Pitch Check")
st.write("Record yourself playing the note, then submit for analysis.")

audio_input = st.audio_input("Record your note", key="pitch_check_audio")

if audio_input:
    if st.button("🔍 Analyze Pitch", use_container_width=True):
        with st.spinner("Analyzing..."):
            try:
                prompt = "Listen to this audio and report the pitch in scientific notation."
                if st.session_state.get('target_key'):
                    prompt += (
                        f" Then compare it to target {st.session_state['target_key']} and include"
                        " cents offset as detected-minus-target (negative means flat, positive means sharp)."
                    )

                if client:
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                        contents=[
                            prompt,
                            types.Part.from_bytes(
                                data=audio_input.read(),
                                mime_type="audio/wav"
                            )
                        ]
                    )
                    text = response.text
                    st.success(text)

                    match = re.search(r"([A-G][#b]?\d)", text)
                    if match:
                        recognized = match.group(1)
                        st.session_state['last_detected_note'] = recognized
                        target_note = st.session_state.get('target_key')
                        st.session_state['last_pitch_cents'] = _compute_cents_offset(target_note, recognized, text)

                        if target_note:
                            is_correct = (recognized == target_note)
                            log_practice_attempt(
                                module="Practice Rooms",
                                source="pitch_check",
                                is_correct=is_correct,
                                target_note=target_note,
                                detected_note=recognized,
                                feedback=text,
                            )
                            if is_correct:
                                st.session_state['consecutive_correct'] += 1
                                show_flash('green')
                                st.success(f"✅ Correct! You played {recognized}")

                                if st.session_state.get('current_drill') == "pentascale":
                                    pattern = st.session_state['pentascale_pattern']
                                    idx = st.session_state.get('pentascale_index', 0) + 1
                                    if idx < len(pattern):
                                        st.session_state['pentascale_index'] = idx
                                        st.session_state['target_key'] = pattern[idx]
                                    else:
                                        st.balloons()
                                        st.success("🎉 Pentascale complete!")
                                        st.session_state['wait_mode'] = False
                                        st.session_state['current_drill'] = None
                                        st.session_state.pop('pentascale_pattern', None)
                                else:
                                    st.session_state['wait_mode'] = False
                            else:
                                st.session_state['consecutive_correct'] = 0
                                show_flash('red')
                                st.warning(f"❌ Expected {target_note}, heard {recognized}. Try again!")
                        else:
                            log_practice_attempt(
                                module="Practice Rooms",
                                source="pitch_check_free_play",
                                is_correct=True,
                                target_note=recognized,
                                detected_note=recognized,
                                feedback=text,
                            )
                            st.info(f"Recognized: {recognized}")
                            show_flash('green')
                    else:
                        st.session_state['last_pitch_cents'] = None
                else:
                    st.info("No API key configured. Pitch analysis unavailable.")
            except Exception as e:
                st.error(f"Analysis error: {e}")

st.divider()

st.header("🎵 Part 2: Sing Then Play")
st.write("**Rule:** If you can sing it, you can play it. Practice ear-to-hand coordination.")

if 'sing_challenge_note' not in st.session_state:
    st.session_state['sing_challenge_note'] = None
if 'sing_recording' not in st.session_state:
    st.session_state['sing_recording'] = None

sing_col1, sing_col2 = st.columns([2, 1])
with sing_col1:
    if st.button("🎲 Generate Sing-Then-Play Challenge", use_container_width=True, type="primary"):
        import random
        note_names = ["C", "D", "E", "F", "G", "A", "B"]
        octaves = [3, 4]
        random_note = f"{random.choice(note_names)}{random.choice(octaves)}"
        st.session_state['sing_challenge_note'] = random_note
        st.session_state['sing_recording'] = None
        st.session_state['play_recording'] = None
        st.rerun()

with sing_col2:
    if st.session_state['sing_challenge_note']:
        if st.button("Clear Sing Challenge", use_container_width=True):
            st.session_state['sing_challenge_note'] = None
            st.session_state['sing_recording'] = None
            st.session_state.pop('play_recording', None)
            st.rerun()

if st.session_state['sing_challenge_note']:
    challenge_note = st.session_state['sing_challenge_note']
    st.markdown(f"""<div style='text-align: center; padding: 25px; background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); border-radius: 15px; margin: 20px 0;'>
        <h2 style='color: white; font-size: 56px; margin: 0; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);'>{challenge_note}</h2>
        <p style='color: rgba(255,255,255,0.9); font-size: 16px; margin-top: 10px;'>Sing/hum this note, then play it</p>
    </div>""", unsafe_allow_html=True)

    step_col1, step_col2 = st.columns(2)

    with step_col1:
        st.subheader("Step 1: Sing/Hum")
        sing_audio = st.audio_input("Record yourself singing/humming the note", key="sing_audio_input")
        if sing_audio:
            st.session_state['sing_recording'] = sing_audio

    with step_col2:
        st.subheader("Step 2: Play It")
        if st.session_state.get('sing_recording'):
            play_audio = st.audio_input("Now play the same note on piano", key="play_audio_input")
            if play_audio:
                st.session_state['play_recording'] = play_audio
        else:
            st.info("Complete Step 1 first")

    if st.session_state.get('sing_recording') and st.session_state.get('play_recording'):
        if st.button("✨ Analyze Both Recordings", use_container_width=True, type="primary"):
            with st.spinner("Comparing your singing to your playing..."):
                try:
                    if client:
                        sing_prompt = f"Listen to this audio. The person is trying to sing/hum the note {challenge_note}. What pitch do you hear in scientific notation? Be brief."
                        sing_response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                            contents=[
                                sing_prompt,
                                types.Part.from_bytes(
                                    data=st.session_state['sing_recording'].getvalue(),
                                    mime_type="audio/wav"
                                )
                            ]
                        )

                        play_prompt = "Listen to this piano note. What pitch do you hear in scientific notation? Be brief."
                        play_response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                            contents=[
                                play_prompt,
                                types.Part.from_bytes(
                                    data=st.session_state['play_recording'].getvalue(),
                                    mime_type="audio/wav"
                                )
                            ]
                        )

                        st.write("**🎤 Your singing:**", sing_response.text)
                        st.write("**🎹 Your playing:**", play_response.text)

                        sing_match = re.search(r"([A-G][#b]?\d)", sing_response.text)
                        play_match = re.search(r"([A-G][#b]?\d)", play_response.text)

                        if sing_match and play_match:
                            sung_note = sing_match.group(1)
                            played_note = play_match.group(1)
                            is_correct = (played_note == challenge_note)
                            log_practice_attempt(
                                module="Practice Rooms",
                                source="sing_then_play",
                                is_correct=is_correct,
                                target_note=challenge_note,
                                detected_note=played_note,
                                feedback=f"sung={sung_note}; played={played_note}",
                            )

                            if sung_note == played_note:
                                st.balloons()
                                st.success(f"🎉 Perfect match! You sang {sung_note} and played {played_note}. You've proven: **If you can sing it, you can play it!**")
                                show_flash('green')
                            else:
                                st.warning(f"Close! You sang {sung_note} but played {played_note}. Keep practicing the connection between your voice and your fingers.")
                                show_flash('red')
                    else:
                        st.info("No API key configured. Pitch analysis unavailable.")
                except Exception as e:
                    st.error(f"Analysis error: {e}")

st.divider()

st.header("🎹 Touch Lab")
st.write("Visual reference for common chord shapes.")

chord_library = {
    "C Major": ["C", "E", "G"],
    "G Major": ["G", "B", "D"],
    "F Major": ["F", "A", "C"],
    "A Minor": ["A", "C", "E"],
    "E Minor": ["E", "G", "B"],
    "D Minor": ["D", "F", "A"]
}

selected_chord = st.selectbox("Select a chord:", list(chord_library.keys()))
notes_in_chord = chord_library[selected_chord]
st.info(f"**{selected_chord}** contains: **{', '.join(notes_in_chord)}**")

keyboard_layout = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
key_cols = st.columns(len(keyboard_layout))

for i, note in enumerate(keyboard_layout):
    with key_cols[i]:
        if note in notes_in_chord:
            st.button(note, type="primary", use_container_width=True, key=f"chord_key_{note}")
        else:
            st.button(note, type="secondary", use_container_width=True, key=f"chord_key_off_{note}")

show_recommended_next(
    page_path="pages/10_Tools.py",
    label="Continue in Learning Tools",
    context="Use Rhythm Room, Theory Games, or Pitch Visualizer for extra reps.",
)
