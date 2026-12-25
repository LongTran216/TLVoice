# RC200 validation

- Full suite: 2128 passed, 6 skipped, 0 failed; 112.81 seconds; exit code 0.
- Target suite: 28 passed, 6.65 seconds.
- Linux / Python 3.13.5. Source launcher worker tests, cached WAV and simulated frozen command; no Windows PyInstaller EXE build or real model inference.
- Manual audiobook launcher test: missing source correctly returned exit 1 and result status failed without GUI.
- No changes to synthesis, timing, quality checks or RAM thresholds.
- See docs/RC200_PRODUCTION_CANDIDATE_VI.md for remaining gates.
