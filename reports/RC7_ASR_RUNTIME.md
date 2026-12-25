# RC7 ASR Runtime & Timing Safety — 18.0.5rc6
Base: 18.0.5rc5 Precision Timing & Recovery.

Implemented: cancellable FFmpeg extraction in private ASR temporary directory, bounded stderr tail, no console window on Windows; monotonic phase-weighted progress for recognition and retry; final cancellation check; onset correction refuses a previous-cue clamp that exceeds the evidence or shift limit; retry filters invalid segment/word intervals. No new dependencies or model changes.

Validation (Linux): targeted 16 passed; full pytest 549 passed, 1 skipped (29.54 s); compileall passed. Actual FFmpeg PCM extraction tested. Phase weights are not measured wall-clock ETA. Cancellation during native model inference remains cooperative. Real Whisper inference, acoustic alignment benchmark, Windows UI/installer and portable offline remain unverified. No RC7 acceptance. All previous backlog items remain open.
