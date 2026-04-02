import streamlit as st
from google.genai import types
import random
import re

# Import shared utilities
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import (
    get_gemini_client,
    show_gemini_key_diagnostics,
    PIANO_COACH_INSTRUCTIONS,
    show_utilities_note,
    initialize_session_state,
    log_practice_attempt,
    render_sidebar_navigation,
    show_page_quickstart,
    show_recommended_next,
)

st.set_page_config(page_title="Song Deconstructor", page_icon="🎵", layout="wide")

# Initialize Gemini client and session state
client = get_gemini_client()
initialize_session_state()
render_sidebar_navigation("pages/30_Songs.py")

# --- PAGE LAYOUT ---
st.title("🎵 Songs")
st.write("Learn the music you love through AI-powered melody extraction.")
show_utilities_note()
show_gemini_key_diagnostics()

show_page_quickstart(
    title="How to use Songs",
    steps=[
        "Upload a short audio clip to extract melody notes.",
        "Review the extracted note sequence and tips.",
        "Send notes to Progress/Practice flow for focused drills.",
        "Optional: use Jam Session for creative landmark reps.",
    ],
    tip="Short, clean clips produce better note extraction.",
)

# Practice Streak Display
streak_col1, streak_col2 = st.columns([3, 1])
with streak_col1:
    st.metric("🔥 Daily Practice Streak", f"{st.session_state['streak_count']} days")
with streak_col2:
    st.caption("Auto-logged from Songs activities")


def log_songs_activity(
    source: str,
    is_correct: bool = True,
    target_note: str | None = None,
    detected_note: str | None = None,
    feedback: str | None = None,
):
    """Record Songs-page activity in persistent practice logs."""
    log_practice_attempt(
        module="Songs",
        source=source,
        is_correct=is_correct,
        target_note=target_note,
        detected_note=detected_note,
        feedback=feedback,
    )

st.divider()

# --- JAM SESSION TOGGLE ---
st.header("🎸 The Jam Session")
st.write("Activate orchestral layers that evolve as you master landmark sequences.")

jam_col1, jam_col2 = st.columns([2, 1])
with jam_col1:
    jam_active = st.toggle(
        "🎹 Activate Jam Session",
        value=st.session_state['jam_session_active'],
        key="jam_toggle"
    )
    st.session_state['jam_session_active'] = jam_active
with jam_col2:
    st.metric("Orchestral Layers", st.session_state['jam_layers'])

if jam_active:
    st.info("🎵 **Jam Mode Active**: Play landmarks in sequence to unlock new layers!")
    
    # Define landmark sequence challenges
    st.subheader("Landmark Sequence Challenge")
    st.write("Play these landmarks in order to unlock the next orchestral layer:")
    
    sequences = [
        ["C4", "F4", "B4"],
        ["C3", "C4", "C5"],
        ["F3", "B3", "F4"],
        ["C4", "E4", "G4"],
    ]
    
    current_layer = min(st.session_state['jam_layers'], len(sequences) - 1)
    if st.session_state['jam_layers'] < len(sequences):
        target_sequence = sequences[current_layer]
        st.info(f"**Level {current_layer + 1}**: {' → '.join(target_sequence)}")
        
        # Track progress
        if 'landmark_progress' not in st.session_state:
            st.session_state['landmark_progress'] = []
        
        progress_text = " → ".join(st.session_state.get('landmark_progress', [])) if st.session_state.get('landmark_progress') else "Ready to start..."
        st.write(f"**Progress**: {progress_text}")
        
        # Manual testing buttons (in real app, this would be audio analysis)
        st.write("**Test Sequence** (for development):")
        test_cols = st.columns(len(target_sequence))
        for i, note in enumerate(target_sequence):
            with test_cols[i]:
                if st.button(f"Play {note}", use_container_width=True, key=f"jam_test_{note}_{i}"):
                    progress = st.session_state.get('landmark_progress', [])
                    if len(progress) <= i:
                        progress.append(note)
                        st.session_state['landmark_progress'] = progress
                        log_songs_activity(
                            source="jam_sequence_step",
                            is_correct=True,
                            target_note=note,
                            detected_note=note,
                            feedback=f"Layer {current_layer + 1} progress",
                        )
                        
                        # Check if sequence complete
                        if progress == target_sequence:
                            st.session_state['jam_layers'] += 1
                            st.session_state['landmark_progress'] = []
                            log_songs_activity(
                                source="jam_sequence_complete",
                                is_correct=True,
                                feedback=f"Unlocked layer {st.session_state['jam_layers']}",
                            )
                            st.balloons()
                            st.success(f"🎉 Layer {st.session_state['jam_layers']} unlocked!")
                            st.rerun()
                    else:
                        expected = target_sequence[len(progress)] if len(progress) < len(target_sequence) else None
                        log_songs_activity(
                            source="jam_sequence_miss",
                            is_correct=False,
                            target_note=expected,
                            detected_note=note,
                            feedback="Sequence reset",
                        )
                        st.error("Wrong note! Sequence reset.")
                        st.session_state['landmark_progress'] = []
                        st.rerun()
    else:
        st.success("🎊 All layers unlocked! You've mastered the jam session!")
    
    # Display active layers
    st.subheader("Active Layers")
    layer_names = ["Foundation (C & F drones)", "Strings pad", "Light percussion", "Harmonic overtones"]
    for i in range(st.session_state['jam_layers']):
        if i < len(layer_names):
            st.write(f"✅ **Layer {i+1}**: {layer_names[i]}")
else:
    st.write("Toggle on to begin the Jam Session challenge.")

st.divider()

# --- SONG UPLOAD & MELODY EXTRACTION ---
st.header("🎼 Melody Extraction")
st.write("Upload a .wav or .mp3 file to extract the primary melodic line.")

# File uploader
uploaded_file = st.file_uploader(
    "Choose an audio file",
    type=["wav", "mp3"],
    help="Select a .wav or .mp3 file containing piano or melodic content"
)

if uploaded_file:
    st.audio(uploaded_file, format='audio/wav')
    
    analyze_col1, analyze_col2 = st.columns([3, 1])
    with analyze_col1:
        st.info(f"**File**: {uploaded_file.name} ({uploaded_file.size} bytes)")
    with analyze_col2:
        analyze_btn = st.button("🔍 Extract Melody", use_container_width=True, type="primary")
    
    if analyze_btn:
        with st.spinner("Analyzing audio and extracting melody..."):
            try:
                if client:
                    # Read audio bytes
                    audio_bytes = uploaded_file.read()
                    mime_type = "audio/wav" if uploaded_file.name.endswith('.wav') else "audio/mpeg"
                    
                    prompt = (
                        "Listen to this audio and identify the primary melodic line. "
                        "Return the notes in order using scientific pitch notation separated by commas "
                        "(e.g., C4, E4, G4, C5). "
                        "After listing the melody, provide advice on adding grace notes, slides, and "
                        "stylistic ornaments to make the phrase sound more professional and expressive."
                    )
                    
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                        contents=[
                            prompt,
                            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
                        ]
                    )
                    
                    text = response.text
                    st.session_state['decon_response'] = text
                    
                    # Extract notes using regex
                    import re
                    notes = re.findall(r"([A-G][#b]?\d)", text)
                    st.session_state['decon_melody'] = notes
                    log_songs_activity(
                        source="melody_extraction",
                        is_correct=True,
                        feedback=f"Extracted {len(notes)} notes from {uploaded_file.name}",
                    )
                    
                    st.success("✅ Melody extracted successfully!")
                else:
                    # Fallback for testing without API key
                    st.session_state['decon_melody'] = ["C4", "E4", "G4", "C5"]
                    st.session_state['decon_response'] = (
                        "Detected melody: C4, E4, G4, C5\n\n"
                        "To add professional flair:\n"
                        "- Add a grace note before the E4 (slide from D#4)\n"
                        "- Use slight rubato on the G4 (stretch the timing)\n"
                        "- Apply vibrato to the final C5 for expression"
                    )
                    log_songs_activity(
                        source="melody_extraction_demo",
                        is_correct=True,
                        feedback=f"Demo extraction for {uploaded_file.name}",
                    )
                    st.success("✅ Melody extracted (demo mode)")
            except Exception as e:
                st.error(f"Analysis error: {e}")

st.divider()

# --- EXTRACTED MELODY DISPLAY ---
if st.session_state.get('decon_melody'):
    st.header("📋 Extracted Melody")
    
    melody = st.session_state['decon_melody']
    st.write("**Note Sequence:**")
    
    # Display notes as large buttons
    note_cols = st.columns(min(len(melody), 8))
    for i, note in enumerate(melody):
        col_idx = i % 8
        with note_cols[col_idx]:
            st.button(note, key=f"melody_note_{i}", use_container_width=True, type="primary")
    
    # Full sequence
    st.code(" → ".join(melody), language=None)
    
    st.divider()
    
    # Coach's advice
    if st.session_state.get('decon_response'):
        st.header("🎓 Coach's Performance Tips")
        
        response_text = st.session_state['decon_response']
        
        # Try to separate melody listing from advice
        lines = response_text.split('\n')
        advice_lines = []
        skip_first = False
        
        for line in lines:
            # Skip lines that look like raw note listings
            if re.match(r'^[A-G][#b]?\d[\s,]+', line.strip()):
                skip_first = True
                continue
            if line.strip():
                advice_lines.append(line)
        
        advice = '\n'.join(advice_lines)
        st.write(advice)
    
    st.divider()
    
    # Practice tools
    st.header("🎯 Practice Tools")
    
    practice_col1, practice_col2 = st.columns(2)
    with practice_col1:
        if st.button("🔄 Clear Melody", use_container_width=True):
            st.session_state['decon_melody'] = []
            st.session_state['decon_response'] = ""
            st.rerun()
    with practice_col2:
        if st.button("📊 Track in Heatmap", use_container_width=True):
            # Initialize accuracy for each note
            if 'accuracy' not in st.session_state:
                st.session_state['accuracy'] = {}
            for note in melody:
                if note not in st.session_state['accuracy']:
                    st.session_state['accuracy'][note] = {'correct': 0, 'incorrect': 0}
            log_songs_activity(
                source="track_melody_in_heatmap",
                is_correct=True,
                feedback=f"Tracked {len(melody)} melody notes in heatmap",
            )
            st.success("Melody notes added to Performance Tracker!")

st.divider()

# --- PROFESSIONAL FLOURISHES GUIDE ---
st.header("✨ Professional Flourishes Guide")
st.write("Techniques to elevate your performance from good to virtuoso.")

techniques = {
    "Grace Notes": {
        "icon": "🎵",
        "description": "Quick ornamental notes played just before the main note",
        "example": "Before C4, quickly play B3 → C4"
    },
    "Rubato": {
        "icon": "⏱️",
        "description": "Slight speeding up or slowing down for expressive freedom",
        "example": "Stretch timing on emotional peaks, compress on transitions"
    },
    "Vibrato": {
        "icon": "〰️",
        "description": "Subtle pitch variation to add warmth (more for sustained notes)",
        "example": "On long notes, gently vary pressure for shimmer"
    },
    "Legato vs Staccato": {
        "icon": "➖",
        "description": "Smooth connected notes (legato) vs short detached (staccato)",
        "example": "Ballads = legato, dance tunes = staccato"
    },
    "Dynamics": {
        "icon": "📊",
        "description": "Volume variation from pianissimo (very soft) to forte (loud)",
        "example": "Start soft, build to climax, fade to finish"
    }
}

for technique, details in techniques.items():
    with st.expander(f"{details['icon']} {technique}"):
        st.write(f"**What it is**: {details['description']}")
        st.write(f"**Example**: {details['example']}")

show_recommended_next(
    page_path="pages/20_Progress.py",
    label="See impact in Progress",
)
