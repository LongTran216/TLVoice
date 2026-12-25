# 18.0.5rc7 — Dubbing, Speaker & Workspace Safety

## Implemented
- Both FFmpeg tempo passes now poll cancellation, terminate active child processes and hide the Windows console. Model synthesis itself remains cooperative; it is not interruptible inside the engine.
- Dubbing mix reads per-cue PCM in five-second blocks, scans output peak with cancellation, rejects non-finite samples, preserves the existing no-speech-truncation policy, and closes the disk-backed timeline before temporary directory cleanup (Windows semantics). Output remains atomically published.
- Speaker sample selection indexes per-speaker intervals with prefix maximum end times; equivalent to the previous overlap rejection for valid intervals, without a full scan of all turns for each candidate. The existing clustering threshold is unchanged; no accuracy improvement claimed.
- Timeline cue summary refreshes after data changes and shows the assigned speaker. Subtitle-removal OCR suggestions are discarded when the source or selected preview time has changed. Existing FFmpeg renderer is unchanged.
- No added dependencies or automatic model downloads.

## Acceptance boundaries
These are incremental changes, not completion of RC7. Full automatic ROI tracking, missed-cue recovery, acoustic/word timing benchmarks, calibrated speaker identification, realtime mixer, full modular workspace, unified scheduler, production model lifecycle and Windows offline installation/portable acceptance remain open. Existing backlog and matrix are retained. Linux tests use Python 3.13; production target remains Python 3.11 on Windows. PySide6 and production model weights are unavailable in this environment. Static callback tests do not establish GUI acceptance.

## Test evidence
Regression run: 553 passed, 1 skipped (before final stale-callback test addition). Final targeted group: 5 passed, including stale callback guard. compileall passed.
