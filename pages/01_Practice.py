import streamlit as st
import random
from google import genai
from google.genai import types

# Import shared utilities
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import (
    get_gemini_client,
    PIANO_COACH_INSTRUCTIONS,
    show_flash,
    show_piano_map,
    show_utilities_note,
    initialize_session_state,
    log_practice_attempt
)

st.set_page_config(page_title="Practice", page_icon="🎹", layout="wide")

# Initialize Gemini client and session state
client = get_gemini_client()
initialize_session_state()

# --- MAIN PAGE ---
st.title("🎹 Practice")
st.write("Research-backed drills to build muscle memory through touch and sound.")
show_utilities_note()

# Practice Streak Display
streak_col1, streak_col2 = st.columns([4, 1])
with streak_col1:
    st.metric("🔥 Daily Practice Streak", f"{st.session_state['streak_count']} days")
with streak_col2:
    pass  # space for alignment

# Button to open piano map
if st.button("🎹 Open Piano Reference", use_container_width=True, type="primary"):
    show_piano_map()

st.divider()

# --- LANDMARK DRILLS ---
st.header("🎯 Landmark Drills")
st.write("Master the three essential tactile anchors: **F**, **B**, and **C4**.")

landmark_options = ["F4", "B4", "C4"]
drill_col1, drill_col2 = st.columns(2)

with drill_col1:
    if st.button("🔄 Start Landmark Drill", use_container_width=True):
        target = random.choice(landmark_options)
        st.session_state['target_key'] = target
        st.session_state['current_drill'] = "landmark"
        st.session_state['wait_mode'] = True
        if client:
            try:
                prompt = f"Ask the student to find {target} using haptic cues (group patterns of black keys). Keep it brief and encouraging."
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                    contents=[prompt]
                )
                st.session_state['drill_instruction'] = response.text
            except Exception as e:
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

if st.session_state.get('wait_mode'):
    st.warning("⏸️ **Wait Mode Active:** Play the correct note to continue.")

st.divider()

# --- PENTASCALES DRILL ---
st.header("🎼 Pentascales: The Five-Finger Pattern")
st.write("Build dexterity with the foundational **C-D-E-F-G** pattern.")

pentascales = {
    "C Pentascale": ["C4", "D4", "E4", "F4", "G4"],
    "G Pentascale": ["G4", "A4", "B4", "C5", "D5"],
    "F Pentascale": ["F4", "G4", "A4", "A#4", "C5"]
}

penta_col1, penta_col2 = st.columns(2)
with penta_col1:
    selected_penta = st.selectbox("Choose a pentascale:", list(pentascales.keys()))

with penta_col2:
    if st.button("🎵 Start Pentascale Drill", use_container_width=True):
        pattern = pentascales[selected_penta]
        st.session_state['target_key'] = pattern[0]  # Start with first note
        st.session_state['current_drill'] = "pentascale"
        st.session_state['pentascale_pattern'] = pattern
        st.session_state['pentascale_index'] = 0
        st.session_state['wait_mode'] = True
        st.session_state['drill_instruction'] = f"Play the {selected_penta}: {' → '.join(pattern)}"
        st.rerun()

if st.session_state.get('pentascale_pattern'):
    pattern = st.session_state['pentascale_pattern']
    idx = st.session_state.get('pentascale_index', 0)
    st.info(f"**Pattern:** {' → '.join(pattern)}")
    if idx < len(pattern):
        st.write(f"**Next note:** {pattern[idx]}")

st.divider()

# --- RANDOM NOTE CHALLENGE ---
st.header("🎲 Random Note Challenge")
st.write("Generate a random note, then play it for pitch verification below.")

challenge_col1, challenge_col2 = st.columns([2, 1])
with challenge_col1:
    if st.button("🎲 Generate Random Note", use_container_width=True, type="primary"):
        # Generate random note from practical range
        note_names = ["C", "D", "E", "F", "G", "A", "B"]
        octaves = [3, 4, 5]  # Practical singing/playing range
        random_note = f"{random.choice(note_names)}{random.choice(octaves)}"
        st.session_state['pitch_challenge_note'] = random_note
        st.session_state['target_key'] = random_note
        st.rerun()

with challenge_col2:
    if st.session_state.get('pitch_challenge_note'):
        if st.button("Clear Challenge", use_container_width=True):
            st.session_state.pop('pitch_challenge_note', None)
            st.session_state.pop('target_key', None)
            st.rerun()

if st.session_state.get('pitch_challenge_note'):
    target_note = st.session_state['pitch_challenge_note']
    st.markdown(f"""<div style='text-align: center; padding: 30px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; margin: 20px 0;'>
        <h1 style='color: white; font-size: 72px; margin: 0; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);'>{target_note}</h1>
        <p style='color: rgba(255,255,255,0.9); font-size: 18px; margin-top: 10px;'>Your target note</p>
    </div>""", unsafe_allow_html=True)

st.divider()

# --- PITCH ANALYSIS ---
st.header("🎤 Part 1: Pitch Check")
st.write("Record yourself playing the note, then submit for analysis.")

audio_input = st.audio_input("Record your note")

if audio_input:
    if st.button("🔍 Analyze Pitch", use_container_width=True):
        with st.spinner("Analyzing..."):
            try:
                prompt = "Listen to this audio and report the pitch in scientific notation."
                if st.session_state.get('target_key'):
                    prompt += f" Then tell me if it matches {st.session_state['target_key']}."
                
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

                    # Parse recognized note
                    import re
                    match = re.search(r"([A-G][#b]?\d)", text)
                    if match:
                        recognized = match.group(1)
                        target = st.session_state.get('target_key')
                        
                        if target:
                            is_correct = (recognized == target)
                            log_practice_attempt(
                                module="Practice",
                                source="pitch_check",
                                is_correct=is_correct,
                                target_note=target,
                                detected_note=recognized,
                                feedback=text,
                            )
                            if is_correct:
                                # CORRECT
                                st.session_state['consecutive_correct'] += 1
                                show_flash('green')
                                st.success(f"✅ Correct! You played {recognized}")
                                
                                # Handle pentascale progression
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
                                    # Exit wait mode for landmark drills
                                    st.session_state['wait_mode'] = False
                            else:
                                # INCORRECT
                                st.session_state['consecutive_correct'] = 0
                                show_flash('red')
                                st.warning(f"❌ Expected {target}, heard {recognized}. Try again!")
                        else:
                            # No target, just log
                            log_practice_attempt(
                                module="Practice",
                                source="pitch_check_free_play",
                                is_correct=True,
                                target_note=recognized,
                                detected_note=recognized,
                                feedback=text,
                            )
                            st.info(f"Recognized: {recognized}")
                            show_flash('green')
                else:
                    st.info("No API key configured. Pitch analysis unavailable.")
            except Exception as e:
                st.error(f"Analysis error: {e}")

st.divider()

# --- SING THEN PLAY ---
st.header("🎵 Part 2: Sing Then Play")
st.write("**Rule:** If you can sing it, you can play it. Practice ear-to-hand coordination.")

if 'sing_challenge_note' not in st.session_state:
    st.session_state['sing_challenge_note'] = None
if 'sing_recording' not in st.session_state:
    st.session_state['sing_recording'] = None

sing_col1, sing_col2 = st.columns([2, 1])
with sing_col1:
    if st.button("🎲 Generate Sing-Then-Play Challenge", use_container_width=True, type="primary"):
        note_names = ["C", "D", "E", "F", "G", "A", "B"]
        octaves = [3, 4]  # Vocal-friendly range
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
                        # Analyze singing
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
                        
                        # Analyze playing
                        play_prompt = f"Listen to this piano note. What pitch do you hear in scientific notation? Be brief."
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
                        
                        # Parse notes
                        import re
                        sing_match = re.search(r"([A-G][#b]?\d)", sing_response.text)
                        play_match = re.search(r"([A-G][#b]?\d)", play_response.text)
                        
                        if sing_match and play_match:
                            sung_note = sing_match.group(1)
                            played_note = play_match.group(1)
                            is_correct = (played_note == challenge_note)
                            log_practice_attempt(
                                module="Practice",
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

# --- TOUCH LAB: CHORD VISUALIZER ---
st.header("🎹 Touch Lab: Chord Visualizer")
st.write("Visual reference for common chord shapes.")

chord_library = {
    "C Major": ["C", "E", "G"],
    "G Major": ["G", "B", "D"],
    "F Major": ["F", "A", "C"],
    "A Minor": ["A", "C", "E"],
    "E Minor": ["E", "G", "B"],
    "D Minor": ["D", "F", "A"]
}

chord_col1, chord_col2 = st.columns(2)
with chord_col1:
    selected_chord = st.selectbox("Select a chord:", list(chord_library.keys()))

notes_in_chord = chord_library[selected_chord]
st.info(f"**{selected_chord}** contains: **{', '.join(notes_in_chord)}**")

# Simple keyboard visualization
keyboard_layout = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
key_cols = st.columns(len(keyboard_layout))

for i, note in enumerate(keyboard_layout):
    with key_cols[i]:
        if note in notes_in_chord:
            st.button(note, type="primary", use_container_width=True, key=f"chord_key_{note}")
        else:
            st.button(note, type="secondary", use_container_width=True, key=f"chord_key_off_{note}")

st.divider()

# --- HAPTIC STRATEGY REMINDER ---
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
