import random
import streamlit as st
import streamlit.components.v1 as components
from google.genai import types

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import get_gemini_client, PIANO_COACH_INSTRUCTIONS, initialize_session_state, show_utilities_note

st.set_page_config(page_title="Utilities", page_icon="🧰", layout="wide")
initialize_session_state()
client = get_gemini_client()

st.title("🧰 Utilities")
st.write("Practice the original standalone tools in one place.")
show_utilities_note(on_utilities_page=True)

sound_tab, touch_tab, rhythm_tab, theory_tab = st.tabs([
    "🎧 Sound Check",
    "🎹 Touch Lab",
    "🥁 Rhythm Room",
    "🃏 Theory Games",
])

with sound_tab:
    st.subheader("Infinite Cello Drone")
    st.caption("Legacy tool: real-time drone synth with vibrato, filter, reverb, and live pitch guidance.")

    synth_html = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body { font-family: "Source Sans Pro", sans-serif; color: #FAFAFA; background-color: transparent; }
        .slider-container { display: flex; align-items: center; margin-bottom: 20px; }
        .slider-label { width: 180px; font-weight: 600; }
        input[type=range] { flex-grow: 1; margin-right: 15px; }
        .slider-value { width: 50px; text-align: right; font-family: monospace; }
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
            background-color: #FF4B4B; color: white; border: none; padding: 12px 24px;
            border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer;
            margin-bottom: 30px; width: 100%;
        }
        #play-btn.playing { background-color: #00CC66; }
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

        function updateLabels() {
            document.getElementById('freq-val').innerText = parseFloat(freqSlider.value).toFixed(1);
            document.getElementById('vib-depth-val').innerText = parseFloat(vibDepthSlider.value).toFixed(1);
            document.getElementById('vib-rate-val').innerText = parseFloat(vibRateSlider.value).toFixed(1);
            document.getElementById('cutoff-val').innerText = cutoffSlider.value;
            document.getElementById('reverb-val').innerText = parseFloat(reverbSlider.value).toFixed(2);
            document.getElementById('vol-val').innerText = parseFloat(volSlider.value).toFixed(2);
            updatePitchGuide();
        }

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
                oscMain.stop();
                oscWarm.stop();
                oscSub.stop();
                lfo.stop();
                isPlaying = false;
                playBtn.innerText = "Play Cello Drone";
                playBtn.classList.remove('playing');
            } else {
                masterGain = audioCtx.createGain();
                masterGain.gain.value = volSlider.value;
                masterGain.connect(audioCtx.destination);

                delay = audioCtx.createDelay();
                delay.delayTime.value = 0.15;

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

                filter = audioCtx.createBiquadFilter();
                filter.type = 'lowpass';
                filter.frequency.value = cutoffSlider.value;
                filter.Q.value = 1;

                filter.connect(masterGain);
                filter.connect(delay);
                delay.connect(feedback);
                feedback.connect(delay);
                delay.connect(masterGain);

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

                lfo = audioCtx.createOscillator();
                lfo.type = 'sine';
                lfo.frequency.value = vibRateSlider.value;

                lfoGain = audioCtx.createGain();
                lfoGain.gain.value = vibDepthSlider.value;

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

    components.html(synth_html, height=620)

with touch_tab:
    st.subheader("Touch Lab: Keyboard Mapper")
    st.caption("Legacy tool: chord randomizer, lock mode, and dexterity drills.")

    chord_library = {
        1: {"C Major": ["C", "E", "G"], "G Major": ["G", "B", "D"], "F Major": ["F", "A", "C"]},
        2: {"A Minor": ["A", "C", "E"], "E Minor": ["E", "G", "B"], "D Minor": ["D", "F", "A"]},
        3: {"C Dominant 7": ["C", "E", "G", "A#"], "G Sus4": ["G", "C", "D"], "A Minor 7": ["A", "C", "E", "G"]},
        4: {"C Major 7": ["C", "E", "G", "B"], "F Major 7": ["F", "A", "C", "E"], "G7": ["G", "B", "D", "F"]},
    }

    max_possible_level = len(chord_library)
    if "utilities_touch_level" not in st.session_state:
        st.session_state.utilities_touch_level = 1
    if "utilities_chord_locked" not in st.session_state:
        st.session_state.utilities_chord_locked = False

    current_level = st.session_state.utilities_touch_level

    available_chords = {}
    for level in range(1, min(current_level, max_possible_level) + 1):
        available_chords.update(chord_library[level])

    head_l, head_r = st.columns([3, 1])
    with head_l:
        st.write(f"**Current Skill Level:** {current_level} / {max_possible_level}")
        st.caption(f"Unlocked Chords in pool: **{len(available_chords)}**")
    with head_r:
        if current_level < max_possible_level and st.button("🌟 Level Up", key="utilities_level_up", use_container_width=True):
            st.session_state.utilities_touch_level += 1
            st.rerun()
        if current_level >= max_possible_level:
            st.success("Max Level")

    if "utilities_active_chord" not in st.session_state:
        st.session_state.utilities_active_chord = random.choice(list(available_chords.keys()))

    controls_l, controls_r = st.columns(2)
    with controls_l:
        st.session_state.utilities_chord_locked = st.toggle(
            "🔒 Lock this chord on screen",
            value=st.session_state.utilities_chord_locked,
            key="utilities_lock_toggle",
        )
    with controls_r:
        if st.button(
            "Draw Another Random Chord",
            type="primary",
            disabled=st.session_state.utilities_chord_locked,
            use_container_width=True,
            key="utilities_draw_chord",
        ):
            st.session_state.utilities_active_chord = random.choice(list(available_chords.keys()))

    selected_chord = st.session_state.utilities_active_chord
    notes_in_chord = available_chords[selected_chord]

    st.info(f"**{selected_chord}** uses: **{', '.join(notes_in_chord)}**")

    keyboard_layout = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    key_cols = st.columns(len(keyboard_layout))

    for i, note in enumerate(keyboard_layout):
        with key_cols[i]:
            if note in notes_in_chord:
                st.button(note, type="primary", use_container_width=True, key=f"utilities_on_{note}_{selected_chord}")
            else:
                st.button(note, type="secondary", use_container_width=True, key=f"utilities_off_{note}_{selected_chord}")

    st.markdown("---")
    st.subheader("Dexterity Drills")
    fingers = ["Thumb (1)", "Index (2)", "Middle (3)", "Ring (4)", "Pinky (5)"]
    if st.button("Generate New Drill", key="utilities_finger_drill"):
        drill = random.sample(fingers, len(fingers))
        st.success(f"Play this sequence: **{' ➔ '.join(drill)}**")

with rhythm_tab:
    st.subheader("Rhythm Room: Timing Coach")
    st.caption("Legacy tool: visual + audio metronome with BPM controls.")

    metronome_html = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body { font-family: "Source Sans Pro", sans-serif; color: #FAFAFA; background-color: transparent; display:flex; flex-direction:column; align-items:center; }
        #visual-cue { width:150px; height:150px; border-radius:50%; background-color:#333; margin:30px auto; transition: background-color 0.05s ease-out, transform 0.05s; box-shadow:0 4px 6px rgba(0,0,0,0.3); }
        #visual-cue.flash { background-color:#00CC66; transform:scale(1.05); box-shadow:0 0 20px #00CC66; }
        .controls { background:#262730; padding:20px; border-radius:10px; width:100%; max-width:400px; }
        .slider-container { display:flex; align-items:center; margin-bottom:20px; }
        .slider-label { width:100px; font-weight:600; }
        input[type=range] { flex-grow:1; margin-right:15px; }
        .slider-value { width:40px; text-align:right; font-family:monospace; font-size:16px; }
        .toggle-container { display:flex; justify-content:space-around; margin-bottom:20px; }
        .toggle-label { font-size:16px; cursor:pointer; display:flex; align-items:center; gap:8px; }
        input[type=checkbox] { width:18px; height:18px; cursor:pointer; }
        #play-btn { background-color:#FF4B4B; color:white; border:none; padding:12px 24px; border-radius:6px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; }
        #play-btn.playing { background-color:#00CC66; }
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
            <label class="toggle-label"><input type="checkbox" id="audio-toggle" checked> Audio Click</label>
            <label class="toggle-label"><input type="checkbox" id="visual-toggle" checked> Visual Flash</label>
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

        bpmSlider.addEventListener('input', () => { bpmVal.innerText = bpmSlider.value; });

        function nextNote() {
            const secondsPerBeat = 60.0 / bpmSlider.value;
            nextNoteTime += secondsPerBeat;
        }

        function playClick(time) {
            if (!audioToggle.checked) return;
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
            setTimeout(() => visualCue.classList.remove('flash'), 100);
        }

        function scheduler() {
            while (nextNoteTime < audioCtx.currentTime + 0.1) {
                playClick(nextNoteTime);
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

    components.html(metronome_html, height=470)

with theory_tab:
    st.subheader("Theory Games")
    st.caption("Legacy tool: sight-reading flashcards + AI tutor.")

    game_col, tutor_col = st.columns([1.5, 1], gap="large")

    with game_col:
        treble_notes = [("c/4", "C"), ("d/4", "D"), ("e/4", "E"), ("f/4", "F"), ("g/4", "G"), ("a/4", "A"), ("b/4", "B"), ("c/5", "C"), ("d/5", "D"), ("e/5", "E"), ("f/5", "F"), ("g/5", "G")]
        bass_notes = [("c/2", "C"), ("d/2", "D"), ("e/2", "E"), ("f/2", "F"), ("g/2", "G"), ("a/2", "A"), ("b/2", "B"), ("c/3", "C"), ("d/3", "D"), ("e/3", "E"), ("f/3", "F"), ("g/3", "G"), ("a/3", "A"), ("b/3", "B"), ("c/4", "C")]

        def generate_new_question():
            clef = random.choice(["treble", "bass"])
            pool = treble_notes if clef == "treble" else bass_notes
            note_data = random.choice(pool)
            st.session_state.utilities_question = {"clef": clef, "vex_note": note_data[0], "answer": note_data[1]}

        if "utilities_question" not in st.session_state:
            generate_new_question()
            st.session_state.utilities_score = 0
            st.session_state.utilities_attempts = 0
            st.session_state.utilities_feedback = ""

        def check_answer(guess):
            st.session_state.utilities_attempts += 1
            correct_answer = st.session_state.utilities_question["answer"]
            if guess == correct_answer:
                st.session_state.utilities_score += 1
                st.session_state.utilities_feedback = f"✅ Correct! That was a {correct_answer}."
            else:
                st.session_state.utilities_feedback = f"❌ Not quite. That was a {correct_answer}."
            generate_new_question()

        score_l, score_r = st.columns([3, 1])
        with score_l:
            if st.session_state.utilities_feedback:
                if "✅" in st.session_state.utilities_feedback:
                    st.success(st.session_state.utilities_feedback)
                else:
                    st.error(st.session_state.utilities_feedback)
            else:
                st.info("What note is displayed below?")
        with score_r:
            st.metric("Score", f"{st.session_state.utilities_score} / {st.session_state.utilities_attempts}")

        clef = st.session_state.utilities_question["clef"]
        vex_note = st.session_state.utilities_question["vex_note"]

        vexflow_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/vexflow@4.2.2/build/cjs/vexflow.js"></script>
            <style>
                body {{ display:flex; justify-content:center; align-items:center; margin:0; background-color:transparent; }}
                #staff-container {{ background-color:white; padding:20px 40px; border-radius:12px; box-shadow:0 4px 6px rgba(0,0,0,0.3); }}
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

        components.html(vexflow_html, height=210)
        st.markdown("---")

        note_cols = st.columns(7)
        notes = ["C", "D", "E", "F", "G", "A", "B"]
        for i, note in enumerate(notes):
            with note_cols[i]:
                st.button(
                    note,
                    key=f"utilities_btn_{note}",
                    on_click=check_answer,
                    args=(note,),
                    use_container_width=True,
                )

    with tutor_col:
        st.subheader("AI Tutor")

        if "utilities_tutor_chat" not in st.session_state:
            st.session_state.utilities_tutor_chat = [
                {
                    "role": "assistant",
                    "content": "I’m your theory tutor. Ask me about reading notes, intervals, or mapping staff notes to your keyboard.",
                }
            ]

        for msg in st.session_state.utilities_tutor_chat:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        if prompt := st.chat_input("Ask the tutor..."):
            st.session_state.utilities_tutor_chat.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.write(prompt)

            if client:
                try:
                    history_lines = []
                    for m in st.session_state.utilities_tutor_chat[-8:]:
                        role = "Student" if m["role"] == "user" else "Tutor"
                        history_lines.append(f"{role}: {m['content']}")

                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        config=types.GenerateContentConfig(system_instruction=PIANO_COACH_INSTRUCTIONS),
                        contents=[
                            "You are acting as a theory tutor inside a flashcard game. Keep responses concise and practical.",
                            "Conversation so far:\n" + "\n".join(history_lines),
                            "Latest student question: " + prompt,
                        ],
                    )
                    tutor_text = response.text
                except Exception as e:
                    tutor_text = f"Tutor unavailable right now: {e}"
            else:
                tutor_text = "Tutor unavailable: set GEMINI_API_KEY to enable AI tutor replies."

            st.session_state.utilities_tutor_chat.append({"role": "assistant", "content": tutor_text})
            with st.chat_message("assistant"):
                st.write(tutor_text)
