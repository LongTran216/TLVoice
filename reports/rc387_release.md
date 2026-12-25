# RC387 – Professional Workspace Integration

Implemented: live preview mixer excludes unavailable/ended/nonseekable tracks before gain normalization and ducking; source initialization precedes enabling sync. Unavailable tracks are paused; ready tracks can resume aligned. No dependencies or model changes. Existing offline mastering path unchanged.

Verification: Qt player behavior exercised with mocks; selected existing regression tests (including FFmpeg tests where available). No Windows/PySide6 live GUI, DPI, full suite, real-time latency benchmark or portable offline acceptance. Preview remains approximate, not LUFS/limiter parity. Inspector and full workspace integration remain open.

........................................................................ [ 71%]
.............................                                            [100%]
101 passed in 7.20s

Python syntax: 886 files parsed.
