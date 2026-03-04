# Changelog

All notable changes to this project are documented in this file.

## 2026-03-04

### Changed
- Replaced the single **Practice** page with a **Practice Rooms** hub.
- Split practice workflow into room-specific pages:
  - `pages/01_Practice_Rooms.py`
  - `pages/02_Landmark_Drills.py`
  - `pages/03_Pentascales.py`
  - `pages/04_Random_Note_Challenge.py`
  - `pages/05_Pitch_Analysis.py`
- Updated home-page wording in `main.py` from "Practice" to "Practice Rooms".
- Updated progress empty-state guidance to point to Practice Rooms.
- Updated `README.md` navigation and room descriptions.
- Added historical naming clarification and migration notes in `REFACTORING_NOTES.md`.

### Notes
- Practice flow remains shared via session state across rooms.
- Practice logging remains active through `log_practice_attempt()`.

## 2026-03-03

### Changed
- Consolidated duplicate shared logic into `utils.py`.
- Centralized:
  - `PIANO_COACH_INSTRUCTIONS`
  - Gemini client setup (`get_gemini_client()`)
  - Session initialization (`initialize_session_state()`)
  - Flash feedback (`show_flash()`)
  - Piano map dialog (`show_piano_map()`)
  - Streak and metrics sync helpers

### Notes
- Historical file names and refactor details are documented in `REFACTORING_NOTES.md`.
