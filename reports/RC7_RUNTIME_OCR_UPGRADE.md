# RC7 — Runtime & OCR Reliability (18.0.5rc3)
Development snapshot, not RC7 acceptance.

Implemented: adaptive CPU thread budget under RAM pressure; serialized SQLite transactions; non-recovering JobStore observer option (default recovery behavior retained); preserve task checkpoints when recording output verification; OCR refinement cross-check; reject unexpectedly short OCR streams; handle plain iterators; bounded batch guard.

Verification: Python 3.13 Linux, 25 targeted tests passed; compileall src/tests passed. No dependency changes. Windows 11 Python 3.11, Qt GUI, actual engine inference, full regression, benchmarking and portable clean-machine checks not performed. No model binaries included.

Remaining: full task ownership/heartbeat, unified GUI integration, PTS OCR, dynamic ROI, ASR/speaker calibration, responsive Inspector/timeline, mixer and dubbing quality, project automation, lockfile and portable acceptance. Existing features retained in source, not fully regression verified.
