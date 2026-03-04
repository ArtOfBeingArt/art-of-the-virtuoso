# Code Duplication Refactoring - Complete

**Date:** 2026-03-03  
**Status:** ✅ Complete

## Summary of Changes

Consolidated duplicate functions and constants across all pages into a centralized `utils.py` file to eliminate code duplication and create a single source of truth.

### Naming Context (Historical vs Current)

This document includes **historical page names** from the 2026-03-03 refactor snapshot.

- `01_Haptic_Lessons.py` → now represented by **Practice Rooms** pages:
    - `pages/01_Practice_Rooms.py`
    - `pages/02_Landmark_Drills.py`
    - `pages/03_Pentascales.py`
    - `pages/04_Random_Note_Challenge.py`
    - `pages/05_Pitch_Analysis.py`
- `10_Studio_Tools.py` → current `pages/10_Tools.py`
- `20_Performance_Tracker.py` → current `pages/20_Progress.py`
- `30_Song_Deconstructor.py` → current `pages/30_Songs.py`

---

## Duplications Found and Fixed

### 1. ✅ **PIANO_COACH_INSTRUCTIONS** (5x duplicate → 1x in utils.py)
**Before:** Defined in `main.py`, `01_Haptic_Lessons.py`, `10_Studio_Tools.py`, `20_Performance_Tracker.py`, `30_Song_Deconstructor.py`  
**After:** Single definition in `utils.py`, imported by all pages  
**Benefit:** Consistent coaching voice across app; single point to update instructions

### 2. ✅ **show_flash()** (3x duplicate → 1x in utils.py)
**Before:** Defined in `main.py`, `01_Haptic_Lessons.py`, `20_Performance_Tracker.py`  
**After:** Single definition in `utils.py` with unified CSS animation  
**Benefit:** Consistent feedback experience across all practice modes

### 3. ✅ **show_piano_map()** (2x duplicate → 1x in utils.py)
**Before:** Basic version in `main.py`; enhanced version in `01_Haptic_Lessons.py`  
**After:** Merged into single flexible function in `utils.py` with optional parameters  
**Benefit:** Reusable across all pages with customization (e.g., target key highlighting)

### 4. ✅ **update_streak()** (duplicated logic → 1x in utils.py)
**Before:** Logic scattered; partially duplicated in `20_Performance_Tracker.py`  
**After:** Single function in `utils.py`  
**Benefit:** Date-based streak logic consistent across all pages

### 5. ✅ **initialize_session_state()** (scattered → 1x in utils.py)
**Before:** Partial initialization in each page  
**After:** Comprehensive initialization in `utils.py` with all necessary keys  
**Benefit:** One-line initialization per page prevents KeyError bugs

### 6. ✅ **Gemini Client Setup** (scattered → 1x in utils.py)
**Before:** Duplicated in multiple pages  
**After:** Single `get_gemini_client()` function in `utils.py`  
**Benefit:** Centralized API key handling

---

## Files Modified

| File | Changes |
|------|---------|
| `utils.py` | ✨ **NEW** - 330 lines of consolidated shared code |
| `pages/01_Haptic_Lessons.py` | Removed: PIANO_COACH_INSTRUCTIONS, FLASH_CSS, show_flash(), show_piano_map() duplicate; Added: utils imports |
| `pages/10_Studio_Tools.py` | Removed: PIANO_COACH_INSTRUCTIONS, session state init;Added: utils imports |
| `pages/20_Performance_Tracker.py` | Removed: PIANO_COACH_INSTRUCTIONS, show_flash(), update_streak(), session state init; Added: utils imports |
| `pages/30_Song_Deconstructor.py` | Removed: PIANO_COACH_INSTRUCTIONS, duplicate session state init; Added: utils imports |
| `pages/1_Sound_Check.py` | ⚠️ **LEGACY** - Still accessible in sidebar; consider removal |
| `pages/2_Touch_Lab.py` | ⚠️ **LEGACY** - Still accessible in sidebar; consider removal |
| `pages/3_Rhythm_Room.py` | ⚠️ **LEGACY** - Still accessible in sidebar; consider removal |
| `pages/4_Theory_Games.py` | ⚠️ **LEGACY** - Still accessible in sidebar; consider removal |

---

## Validation Results (Historical Snapshot: 2026-03-03)

✅ All pages compile successfully:
- `01_Haptic_Lessons.py`
- `10_Studio_Tools.py`
- `20_Performance_Tracker.py`
- `30_Song_Deconstructor.py`
- `utils.py`
- `main.py` (unchanged, still works with legacy code)

---

## ⚠️ Legacy Pages Issue (Historical Snapshot: 2026-03-03)

At that time, the old pages (1-4) were still present and appearing in the Streamlit sidebar:
- `pages/1_Sound_Check.py` (now in 10_Studio_Tools.py Tab 1)
- `pages/2_Touch_Lab.py` (now in 01_Haptic_Lessons.py)
- `pages/3_Rhythm_Room.py` (now in 10_Studio_Tools.py Tab 2)
- `pages/4_Theory_Games.py` (now in 10_Studio_Tools.py Tab 3)

### Recommendation:
**Delete these legacy files** to avoid user confusion. They duplicate functionality that's now consolidated in the new pages:

```bash
rm pages/1_Sound_Check.py
rm pages/2_Touch_Lab.py
rm pages/3_Rhythm_Room.py
rm pages/4_Theory_Games.py
```

---

## How to Use Shared Functions in New Pages

Example for future pages or modifications:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import (
    get_gemini_client,
    PIANO_COACH_INSTRUCTIONS,
    show_flash,
    show_piano_map,
    initialize_session_state,
    update_streak,
)

client = get_gemini_client()
initialize_session_state()

# Use in code:
show_flash('green')
show_piano_map(show_target_highlight=True, target_key="C4")
update_streak()
```

---

## Benefits of This Refactoring

1. **DRY Principle** - No more code duplication
2. **Maintainability** - Update once, affects all pages
3. **Consistency** - Unified behavior across the app
4. **Bug Prevention** - Single source of truth for critical logic
5. **Cleaner Pages** - Each page focused on its own functionality
6. **Easier Testing** - Can test utils functions independently

---

## Next Steps (Optional)

1. Delete legacy pages (1-4) if not needed
2. Consider moving `main.py` to also use `utils.py` for consistency
3. Add import checks to prevent circular dependencies
4. Test the app with `streamlit run main.py` to verify all pages work correctly

---

## Update: Practice Rooms Migration

**Date:** 2026-03-04  
**Status:** ✅ Complete

### What changed

- Renamed the old single **Practice** page into a **Practice Rooms** hub.
- Split one large practice workflow into focused room pages:
    - `pages/01_Practice_Rooms.py`
    - `pages/02_Landmark_Drills.py`
    - `pages/03_Pentascales.py`
    - `pages/04_Random_Note_Challenge.py`
    - `pages/05_Pitch_Analysis.py`
- Updated home page wording in `main.py` from "Practice" to "Practice Rooms".
- Updated `README.md` navigation and page descriptions to match the room-based structure.

### Functional notes

- Session-state based practice flow remains shared across rooms (targets/drill state persist as users move between pages).
- `Pitch Analysis` now hosts:
    - Visual Pitch Analyzer
    - Pitch Check
    - Sing Then Play
    - Touch Lab
- Practice logging remains intact via `log_practice_attempt()` with module label `Practice Rooms` for migrated flows.
