import streamlit as st
import streamlit.components.v1 as components
import random
import re
import plotly.graph_objects as go
from google import genai
from google.genai import types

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
    render_sidebar_navigation,
    show_page_quickstart,
    show_recommended_next,
)

st.set_page_config(page_title="Learning Tools", page_icon="🧰", layout="wide")

# Initialize Gemini client and session state
client = get_gemini_client()
initialize_session_state()
render_sidebar_navigation("pages/10_Tools.py")

# --- PAGE LAYOUT ---
st.title("🧰 Learning Tools")
st.write("Professional utilities for practice, timing, and theory mastery.")
show_utilities_note()
show_gemini_key_diagnostics()

show_page_quickstart(
    title="How to use Learning Tools",
    steps=[
        "Use Sound Check for tone and listening practice.",
        "Use Rhythm Room to build timing consistency.",
        "Use Theory Games for note recognition and ear training.",
        "Use Pitch Visualizer to compare target vs detected notes.",
    ],
    tip="These tools are best used after a short Practice Rooms session.",
)

# Practice Streak Display
st.metric("🔥 Daily Practice Streak", f"{st.session_state['streak_count']} days")
st.divider()

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["🎧 Sound Check", "🥁 Rhythm Room", "🃏 Theory Games", "📈 Pitch Visualizer"])

# ==========================================
# TAB 1: SOUND CHECK
# ==========================================
with tab1:
    st.subheader("Infinite Cello Drone")
    st.caption("Legacy tool: real-time drone synth with vibrato, filter, reverb, and live pitch guidance.")
    
    # Web Audio API Cello Drone
    synth_html = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {
            font-family: "Source Sans Pro", sans-serif;
            color: #FAFAFA;
            background-color: transparent;
        }
        .slider-container {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
        }
        .slider-label {
            width: 180px;
            font-weight: 600;
        }
        input[type=range] {
            flex-grow: 1;
            margin-right: 15px;
        }
        .slider-value {
            width: 50px;
            text-align: right;
            font-family: monospace;
        }
        #note-readout {
            margin: 8px 0 22px 0;
            padding: 12px 14px;
            border-radius: 8px;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.15);
            line-height: 1.55;
        }
        #note-readout .line { margin: 0; font-size: 15px; }
        #pitch-direction { font-weight: 600; }
        #play-btn {
            background-color: #FF4B4B;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            margin-bottom: 30px;
            width: 100%;
        }
        #play-btn.playing {
            background-color: #00CC66;
        }
    </style>
    </head>
    <body>

        <button id="play-btn">Play Cello Drone</button>

        <div class="slider-container">
            <div class="slider-label">Base Frequency (Hz)</div>
            <input type="range" id="freq" min="50" max="500" value="100" step="1">
            <div class="slider-value" id="freq-val">100</div>
        </div>

        <div id="note-readout">
            <p class="line" id="current-pitch">Current: 100.0 Hz</p>
            <p class="line" id="nearest-note">Nearest note: G2 (98.0 Hz)</p>
            <p class="line" id="pitch-offset">Offset: +35 cents</p>
            <p class="line" id="pitch-direction">Guidance: Slide left to lower pitch.</p>
        </div>

        <div class="slider-container">
            <div class="slider-label">Vibrato Depth</div>
            <input type="range" id="vib-depth" min="0" max="8" value="1.8" step="0.1">
            <div class="slider-value" id="vib-depth-val">1.8</div>
        </div>

        <div class="slider-container">
            <div class="slider-label">Vibrato Rate (Hz)</div>
            <input type="range" id="vib-rate" min="0.5" max="10" value="3" step="0.1">
            <div class="slider-value" id="vib-rate-val">3.0</div>
        </div>

        <div class="slider-container">
            <div class="slider-label">Low-Pass Cutoff (Hz)</div>
            <input type="range" id="cutoff" min="100" max="5000" value="700" step="10">
            <div class="slider-value" id="cutoff-val">700</div>
        </div>
        
        <div class="slider-container">
            <div class="slider-label">Hall Size (Reverb)</div>
            <input type="range" id="reverb" min="0" max="0.9" value="0.5" step="0.05">
            <div class="slider-value" id="reverb-val">0.5</div>
        </div>

        <div class="slider-container">
            <div class="slider-label">Volume</div>
            <input type="range" id="vol" min="0" max="1" value="0.7" step="0.05">
            <div class="slider-value" id="vol-val">0.7</div>
        </div>

    <script>
        let audioCtx;
        let oscMain, oscWarm, oscSub, lfo, lfoGain;
        let lowShelf, highShelf, filter, masterGain, delay, feedback;
        let isPlaying = false;

        const playBtn = document.getElementById('play-btn');
        const freqSlider = document.getElementById('freq');
        const vibDepthSlider = document.getElementById('vib-depth');
        const vibRateSlider = document.getElementById('vib-rate');
        const cutoffSlider = document.getElementById('cutoff');
        const reverbSlider = document.getElementById('reverb');
        const volSlider = document.getElementById('vol');
        const currentPitchEl = document.getElementById('current-pitch');
        const nearestNoteEl = document.getElementById('nearest-note');
        const pitchOffsetEl = document.getElementById('pitch-offset');
        const pitchDirectionEl = document.getElementById('pitch-direction');

        const noteNames = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

        function nearestNoteData(freq) {
            const midi = Math.round(69 + 12 * Math.log2(freq / 440));
            const nearestFreq = 440 * Math.pow(2, (midi - 69) / 12);
            const cents = 1200 * Math.log2(freq / nearestFreq);
            const noteIndex = ((midi % 12) + 12) % 12;
            const octave = Math.floor(midi / 12) - 1;
            return {
                label: `${noteNames[noteIndex]}${octave}`,
                nearestFreq,
                cents,
                diffHz: freq - nearestFreq,
            };
        }

        function updatePitchGuide() {
            const freq = parseFloat(freqSlider.value);
            const note = nearestNoteData(freq);
            const centsRounded = Math.round(note.cents);

            currentPitchEl.innerText = `Current: ${freq.toFixed(1)} Hz`;
            nearestNoteEl.innerText = `Nearest note: ${note.label} (${note.nearestFreq.toFixed(1)} Hz)`;
            pitchOffsetEl.innerText = `Offset: ${(centsRounded >= 0 ? '+' : '')}${centsRounded} cents`;

            const absCents = Math.abs(note.cents);
            if (absCents <= 5) {
                pitchDirectionEl.innerText = 'Guidance: In tune. Hold this spot.';
            } else if (note.cents > 0) {
                const closeness = absCents <= 35 ? 'You are close. ' : '';
                pitchDirectionEl.innerText = `Guidance: ${closeness}Slide left to lower pitch (${Math.abs(note.diffHz).toFixed(1)} Hz).`;
            } else {
                const closeness = absCents <= 35 ? 'You are close. ' : '';
                pitchDirectionEl.innerText = `Guidance: ${closeness}Slide right to raise pitch (${Math.abs(note.diffHz).toFixed(1)} Hz).`;
            }
        }

        function setDroneFrequency(baseFreq) {
            if (!oscMain || !oscWarm || !oscSub) return;
            oscMain.frequency.setTargetAtTime(baseFreq, audioCtx.currentTime, 0.05);
            oscWarm.frequency.setTargetAtTime(baseFreq * 2, audioCtx.currentTime, 0.05);
            oscSub.frequency.setTargetAtTime(baseFreq * 0.5, audioCtx.currentTime, 0.05);
        }

        // Update text labels when sliders move
        function updateLabels() {
            document.getElementById('freq-val').innerText = parseFloat(freqSlider.value).toFixed(1);
            document.getElementById('vib-depth-val').innerText = parseFloat(vibDepthSlider.value).toFixed(1);
            document.getElementById('vib-rate-val').innerText = parseFloat(vibRateSlider.value).toFixed(1);
            document.getElementById('cutoff-val').innerText = cutoffSlider.value;
            document.getElementById('reverb-val').innerText = parseFloat(reverbSlider.value).toFixed(2);
            document.getElementById('vol-val').innerText = parseFloat(volSlider.value).toFixed(2);
            updatePitchGuide();
        }

        // Attach event listeners to sliders to update audio nodes in real-time
        [freqSlider, vibDepthSlider, vibRateSlider, cutoffSlider, reverbSlider, volSlider].forEach(slider => {
            slider.addEventListener('input', () => {
                updateLabels();
                if (isPlaying) {
                    setDroneFrequency(parseFloat(freqSlider.value));
                    lfoGain.gain.setTargetAtTime(vibDepthSlider.value, audioCtx.currentTime, 0.05);
                    lfo.frequency.setTargetAtTime(vibRateSlider.value, audioCtx.currentTime, 0.05);
                    filter.frequency.setTargetAtTime(cutoffSlider.value, audioCtx.currentTime, 0.05);
                    masterGain.gain.setTargetAtTime(volSlider.value, audioCtx.currentTime, 0.05);
                    feedback.gain.setTargetAtTime(reverbSlider.value, audioCtx.currentTime, 0.05);
                }
            });
        });

        playBtn.addEventListener('click', () => {
            if (!audioCtx) {
                audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            }

            if (isPlaying) {
                // Stop Audio
                oscMain.stop();
                oscWarm.stop();
                oscSub.stop();
                lfo.stop();
                isPlaying = false;
                playBtn.innerText = "Play Cello Drone";
                playBtn.classList.remove('playing');
            } else {
                // Start Audio
                
                // 1. Master Volume
                masterGain = audioCtx.createGain();
                masterGain.gain.value = volSlider.value;
                masterGain.connect(audioCtx.destination);

                // 2. Delay / Fake Reverb setup
                delay = audioCtx.createDelay();
                delay.delayTime.value = 0.15; // 150ms delay
                
                feedback = audioCtx.createGain();
                feedback.gain.value = reverbSlider.value;

                lowShelf = audioCtx.createBiquadFilter();
                lowShelf.type = 'lowshelf';
                lowShelf.frequency.value = 220;
                lowShelf.gain.value = 6;

                highShelf = audioCtx.createBiquadFilter();
                highShelf.type = 'highshelf';
                highShelf.frequency.value = 2400;
                highShelf.gain.value = -7;

                // 3. Main Filter
                filter = audioCtx.createBiquadFilter();
                filter.type = 'lowpass';
                filter.frequency.value = cutoffSlider.value;
                filter.Q.value = 1;

                // Route filter -> delay -> feedback -> delay
                filter.connect(masterGain);
                filter.connect(delay);
                delay.connect(feedback);
                feedback.connect(delay);
                delay.connect(masterGain); // Send echoes to main output

                const droneBus = audioCtx.createGain();
                droneBus.gain.value = 0.95;

                oscMain = audioCtx.createOscillator();
                oscMain.type = 'triangle';

                oscWarm = audioCtx.createOscillator();
                oscWarm.type = 'sawtooth';

                oscSub = audioCtx.createOscillator();
                oscSub.type = 'sine';

                const mainGain = audioCtx.createGain();
                mainGain.gain.value = 0.62;

                const warmGain = audioCtx.createGain();
                warmGain.gain.value = 0.22;

                const subGain = audioCtx.createGain();
                subGain.gain.value = 0.16;

                // 5. LFO for Vibrato
                lfo = audioCtx.createOscillator();
                lfo.type = 'sine';
                lfo.frequency.value = vibRateSlider.value;
                
                lfoGain = audioCtx.createGain();
                lfoGain.gain.value = vibDepthSlider.value;

                // Connect LFO -> LFO Gain -> Oscillator Frequencies
                lfo.connect(lfoGain);
                lfoGain.connect(oscMain.frequency);
                lfoGain.connect(oscWarm.frequency);
                lfoGain.connect(oscSub.frequency);

                oscMain.connect(mainGain);
                oscWarm.connect(warmGain);
                oscSub.connect(subGain);
                mainGain.connect(droneBus);
                warmGain.connect(droneBus);
                subGain.connect(droneBus);

                droneBus.connect(lowShelf);
                lowShelf.connect(highShelf);
                highShelf.connect(filter);

                setDroneFrequency(parseFloat(freqSlider.value));

                // Start generators
                oscMain.start();
                oscWarm.start();
                oscSub.start();
                lfo.start();

                isPlaying = true;
                playBtn.innerText = "Stop Cello Drone";
                playBtn.classList.add('playing');
            }
        });

        updateLabels();
    </script>
    </body>
    </html>
    """
    
    components.html(synth_html, height=660)
    
    st.divider()
    
    # C4 Pitch Analysis
    st.subheader("🎤 C4 Pitch Check")
    st.write("Play Middle C (C4) and verify your accuracy.")
    
    audio_input = st.audio_input("Record C4", key="sound_check_audio")
    
    if audio_input:
        if st.button("Analyze C4 Pitch", use_container_width=True):
            with st.spinner("Analyzing..."):
                try:
                    if client:
                        prompt = "Listen to this audio and report the pitch in scientific notation. Is this Middle C (C4)?"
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
                        
                        # Check if C4 was detected
                        import re
                        match = re.search(r"C4", text, re.IGNORECASE)
                        if match:
                            st.balloons()
                            st.success("✅ Perfect! That's Middle C!")
                        else:
                            st.warning("Not quite C4. Try again!")
                    else:
                        st.info("No API key configured. Pitch analysis unavailable.")
                except Exception as e:
                    st.error(f"Analysis error: {e}")

# ==========================================
# TAB 2: RHYTHM ROOM
# ==========================================
with tab2:
    st.subheader("Rhythm Room: Timing Coach")
    st.caption("Legacy tool: visual + audio metronome with BPM controls.")
    
    # Wait Mode Toggle
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("⏸️ Wait Mode")
    with col2:
        wait_mode = st.toggle("Enable", value=st.session_state['wait_mode_active'], key="wait_mode_toggle")
        st.session_state['wait_mode_active'] = wait_mode
    
    if wait_mode:
        st.warning("⏸️ **Wait Mode Active**: The metronome will pause until you signal readiness.")
        st.info("This mode is designed to help you internalize timing without external cues.")
    
    st.divider()
    
    # Metronome Component
    metronome_html = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {
            font-family: "Source Sans Pro", sans-serif;
            color: #FAFAFA;
            background-color: transparent;
            display: flex;
            flex-direction: column;
            align-items: center;
        }
        #visual-cue {
            width: 150px;
            height: 150px;
            border-radius: 50%;
            background-color: #333;
            margin: 30px auto;
            transition: background-color 0.05s ease-out, transform 0.05s;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }
        /* The active flash state */
        #visual-cue.flash {
            background-color: #00CC66;
            transform: scale(1.05);
            box-shadow: 0 0 20px #00CC66;
        }
        .controls {
            background: #262730;
            padding: 20px;
            border-radius: 10px;
            width: 100%;
            max-width: 400px;
        }
        .slider-container {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
        }
        .slider-label {
            width: 100px;
            font-weight: 600;
        }
        input[type=range] {
            flex-grow: 1;
            margin-right: 15px;
        }
        .slider-value {
            width: 40px;
            text-align: right;
            font-family: monospace;
            font-size: 16px;
        }
        .toggle-container {
            display: flex;
            justify-content: space-around;
            margin-bottom: 20px;
        }
        .toggle-label {
            font-size: 16px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        input[type=checkbox] {
            width: 18px;
            height: 18px;
            cursor: pointer;
        }
        #play-btn {
            background-color: #FF4B4B;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            width: 100%;
        }
        #play-btn.playing {
            background-color: #00CC66;
        }
    </style>
    </head>
    <body>

        <div id="visual-cue"></div>

        <div class="controls">
            <div class="slider-container">
                <div class="slider-label">Tempo (BPM)</div>
                <input type="range" id="bpm" min="40" max="200" value="90" step="1">
                <div class="slider-value" id="bpm-val">90</div>
            </div>

            <div class="toggle-container">
                <label class="toggle-label">
                    <input type="checkbox" id="audio-toggle" checked> Audio Click
                </label>
                <label class="toggle-label">
                    <input type="checkbox" id="visual-toggle" checked> Visual Flash
                </label>
            </div>

            <button id="play-btn">Start Metronome</button>
        </div>

    <script>
        let audioCtx;
        let isPlaying = false;
        let timerID;
        let nextNoteTime = 0.0;
        
        const bpmSlider = document.getElementById('bpm');
        const bpmVal = document.getElementById('bpm-val');
        const playBtn = document.getElementById('play-btn');
        const audioToggle = document.getElementById('audio-toggle');
        const visualToggle = document.getElementById('visual-toggle');
        const visualCue = document.getElementById('visual-cue');

        // Update BPM text
        bpmSlider.addEventListener('input', () => {
            bpmVal.innerText = bpmSlider.value;
        });

        function nextNote() {
            const secondsPerBeat = 60.0 / bpmSlider.value;
            nextNoteTime += secondsPerBeat;
        }

        function playClick(time) {
            if (!audioToggle.checked) return;
            
            // Create a short, sharp "tick" sound
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            
            osc.frequency.value = 800;
            
            gain.gain.setValueAtTime(1, time);
            gain.gain.exponentialRampToValueAtTime(0.001, time + 0.1);
            
            osc.start(time);
            osc.stop(time + 0.1);
        }

        function flashVisual() {
            if (!visualToggle.checked) return;
            
            visualCue.classList.add('flash');
            // Remove the flash class quickly to create a pulse effect
            setTimeout(() => {
                visualCue.classList.remove('flash');
            }, 100); 
        }

        function scheduler() {
            // Schedule notes slightly ahead of time for perfect precision
            while (nextNoteTime < audioCtx.currentTime + 0.1) {
                playClick(nextNoteTime);
                
                // Sync the visual flash with the audio schedule
                let timeUntilNote = (nextNoteTime - audioCtx.currentTime) * 1000;
                setTimeout(flashVisual, Math.max(0, timeUntilNote));
                
                nextNote();
            }
            timerID = setTimeout(scheduler, 25.0);
        }

        playBtn.addEventListener('click', () => {
            if (!audioCtx) {
                audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            }

            if (isPlaying) {
                clearTimeout(timerID);
                isPlaying = false;
                playBtn.innerText = "Start Metronome";
                playBtn.classList.remove('playing');
            } else {
                if (audioCtx.state === 'suspended') {
                    audioCtx.resume();
                }
                isPlaying = true;
                nextNoteTime = audioCtx.currentTime + 0.05;
                scheduler();
                playBtn.innerText = "Stop Metronome";
                playBtn.classList.add('playing');
            }
        });
    </script>
    </body>
    </html>
    """
    
    components.html(metronome_html, height=500)
    
    st.divider()
    
    # Preset Drones for practice
    st.subheader("🎵 Practice Drones")
    st.write("Simple harmonic drones to practice against.")
    
    drone_col1, drone_col2 = st.columns(2)
    with drone_col1:
        st.info("**C Drone** - Root note at 261.63 Hz (C4)")
    with drone_col2:
        st.info("**F Drone** - Fourth at 349.23 Hz (F4)")

# ==========================================
# TAB 3: THEORY GAMES
# ==========================================
with tab3:
    st.subheader("Theory Games")
    st.caption("Legacy tool: sight-reading flashcards + AI tutor.")
    
    # Initialize Theory Games session state
    if "tutor_chat" not in st.session_state:
        st.session_state.tutor_chat = []
        st.session_state.tutor_chat.append({
            "role": "model", 
            "content": "Hello! I'm your AI Theory Tutor. Ask me anything about reading music, mnemonics, or mapping these notes to your 88 keys!"
        })
    
    if "current_question" not in st.session_state:
        def generate_new_question():
            treble_notes = [
                ("c/4", "C"), ("d/4", "D"), ("e/4", "E"), ("f/4", "F"), 
                ("g/4", "G"), ("a/4", "A"), ("b/4", "B"), ("c/5", "C"), 
                ("d/5", "D"), ("e/5", "E"), ("f/5", "F"), ("g/5", "G")
            ]
            bass_notes = [
                ("c/2", "C"), ("d/2", "D"), ("e/2", "E"), ("f/2", "F"), 
                ("g/2", "G"), ("a/2", "A"), ("b/2", "B"), ("c/3", "C"), 
                ("d/3", "D"), ("e/3", "E"), ("f/3", "F"), ("g/3", "G"), 
                ("a/3", "A"), ("b/3", "B"), ("c/4", "C")
            ]
            clef = random.choice(["treble", "bass"])
            pool = treble_notes if clef == "treble" else bass_notes
            note_data = random.choice(pool)
            st.session_state.current_question = {
                "clef": clef, 
                "vex_note": note_data[0], 
                "answer": note_data[1]
            }
        
        generate_new_question()
        st.session_state.score = 0
        st.session_state.attempts = 0
        st.session_state.feedback = ""
    
    # Layout: Game on left, Tutor on right
    game_col, tutor_col = st.columns([1.5, 1], gap="large")
    
    with game_col:
        st.subheader("Sight Reading Practice")
        
        def check_answer(guess):
            st.session_state.attempts += 1
            correct_answer = st.session_state.current_question["answer"]
            if guess == correct_answer:
                st.session_state.score += 1
                st.session_state.feedback = f"✅ Correct! That was a {correct_answer}."
            else:
                st.session_state.feedback = f"❌ Not quite. That was a {correct_answer}."
            
            # Generate new question
            treble_notes = [
                ("c/4", "C"), ("d/4", "D"), ("e/4", "E"), ("f/4", "F"), 
                ("g/4", "G"), ("a/4", "A"), ("b/4", "B"), ("c/5", "C"), 
                ("d/5", "D"), ("e/5", "E"), ("f/5", "F"), ("g/5", "G")
            ]
            bass_notes = [
                ("c/2", "C"), ("d/2", "D"), ("e/2", "E"), ("f/2", "F"), 
                ("g/2", "G"), ("a/2", "A"), ("b/2", "B"), ("c/3", "C"), 
                ("d/3", "D"), ("e/3", "E"), ("f/3", "F"), ("g/3", "G"), 
                ("a/3", "A"), ("b/3", "B"), ("c/4", "C")
            ]
            clef = random.choice(["treble", "bass"])
            pool = treble_notes if clef == "treble" else bass_notes
            note_data = random.choice(pool)
            st.session_state.current_question = {
                "clef": clef, 
                "vex_note": note_data[0], 
                "answer": note_data[1]
            }
        
        score_col1, score_col2 = st.columns([3, 1])
        with score_col1:
            if st.session_state.feedback:
                if "✅" in st.session_state.feedback:
                    st.success(st.session_state.feedback)
                else:
                    st.error(st.session_state.feedback)
            else:
                st.info("What note is displayed below?")
        with score_col2:
            st.metric("Score", f"{st.session_state.score} / {st.session_state.attempts}")
        
        clef = st.session_state.current_question["clef"]
        vex_note = st.session_state.current_question["vex_note"]
        
        vexflow_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/vexflow@4.2.2/build/cjs/vexflow.js"></script>
            <style>
                body {{ display: flex; justify-content: center; align-items: center; margin: 0; background-color: transparent; }}
                #staff-container {{ background-color: white; padding: 20px 40px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }}
            </style>
        </head>
        <body>
            <div id="staff-container"></div>
            <script>
                const {{ Renderer, Stave, StaveNote, Voice, Formatter }} = Vex.Flow;
                const div = document.getElementById("staff-container");
                const renderer = new Renderer(div, Renderer.Backends.SVG);
                renderer.resize(200, 150);
                const context = renderer.getContext();
                const stave = new Stave(10, 20, 180);
                stave.addClef("{clef}").setContext(context).draw();
                const note = new StaveNote({{ clef: "{clef}", keys: ["{vex_note}"], duration: "w" }});
                const voice = new Voice({{ num_beats: 4, beat_value: 4 }});
                voice.addTickables([note]);
                new Formatter().joinVoices([voice]).format([voice], 150);
                voice.draw(context, stave);
            </script>
        </body>
        </html>
        """
        components.html(vexflow_html, height=200)
        
        st.markdown("---")
        st.subheader("Select the Note:")
        button_cols = st.columns(7)
        notes = ["C", "D", "E", "F", "G", "A", "B"]
        for i, note in enumerate(notes):
            with button_cols[i]:
                st.button(
                    note, 
                    key=f"theory_btn_{note}", 
                    on_click=check_answer, 
                    args=(note,), 
                    use_container_width=True
                )
    
    with tutor_col:
        st.subheader("AI Tutor")
        
        # Display chat history
        for msg in st.session_state.tutor_chat:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask a question about this note..."):
            # Display user message
            with st.chat_message("user"):
                st.write(prompt)
            st.session_state.tutor_chat.append({"role": "user", "content": prompt})
            
            # Call AI if available
            if client:
                try:
                    # Format history for API
                    history_for_api = []
                    for m in st.session_state.tutor_chat[:-1]:
                        role = "user" if m["role"] == "user" else "model"
                        history_for_api.append({"role": role, "parts": [m["content"]]})
                    
                    # Tutor persona
                    tutor_instruction = """
                    You are a brilliant, slightly grumpy, but ultimately helpful music theory tutor. 
                    You have zero patience for sycophancy. If the user asks a great question, tell them. 
                    If they ask something obvious, feel free to give them a (funny) hard time about it. 
                    Your goal is to help them map sheet music to an 88-key keyboard. 
                    Always prioritize being on-point and witty over being overly polite.
                    """
                    
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        config=types.GenerateContentConfig(system_instruction=tutor_instruction),
                        contents=prompt
                    )
                    
                    # Display AI response
                    with st.chat_message("model"):
                        st.write(response.text)
                    st.session_state.tutor_chat.append({"role": "model", "content": response.text})
                except Exception as e:
                    with st.chat_message("model"):
                        st.write(f"Error: {e}")
                    st.session_state.tutor_chat.append({"role": "model", "content": f"Error: {e}"})
            else:
                with st.chat_message("model"):
                    st.write("No API key configured. AI tutor unavailable.")
                st.session_state.tutor_chat.append({"role": "model", "content": "No API key configured."})

# ==========================================
# TAB 4: PITCH VISUALIZER
# ==========================================
with tab4:
    st.subheader("Pitch Visualizer")
    st.caption("Compare target and detected notes on a semitone scale.")

    note_index = {
        "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
        "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
        "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
    }

    def note_to_value(note: str | None):
        if not note:
            return None
        match = re.fullmatch(r"([A-G][#b]?)(\d)", note)
        if not match:
            return None
        name, octave = match.group(1), int(match.group(2))
        if name not in note_index:
            return None
        return octave * 12 + note_index[name]

    target_note = st.session_state.get("target_key")
    detected_note = st.session_state.get("last_detected_note")

    c1, c2 = st.columns(2)
    with c1:
        st.info(f"Target: {target_note or 'None'}")
    with c2:
        st.info(f"Detected: {detected_note or 'None'}")

    target_val = note_to_value(target_note)
    detected_val = note_to_value(detected_note)

    if target_val is None and detected_val is None:
        st.warning("No pitch data yet. Generate/record a note in Practice Rooms → Pitch Analysis.")
    else:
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

show_recommended_next(
    page_path="pages/20_Progress.py",
    label="Review your Progress",
    context="Check what improved and what to focus on next.",
)
