# RC691
- Balanced row lengths in shared compact command bars (e.g. 7 buttons: 3/2/2).
- Child visibility, font and style changes and layout requests trigger a parent-owned single-shot timer for reflow.
- Existing callbacks and ASR/TTS unchanged.
- 16 selected tests passed, 1 Qt geometry test skipped. Initial AST check detected misplaced hook; corrected and rerun.
- 5,050 count/capacity combinations tested for pure geometry invariants.
- No actual Windows or Qt visual validation; not a whole-app design overhaul.
