# RC188 validation
- RC187 archive extracted as base.
- Selected regression: 84 passed in 8.37s; expanded selected regression: 226 passed in 25.05s (overlap; do not add totals).
- Final RC188 tests: 5 passed (see log), including actual Python subprocess with cached WAV, exact PCM and timing parity; deterministic fake VieNeu SDK subprocess, simulated RAM pause, manual checkpoint resume, existing output preserved, no internal TTS history rows; invalid job and cancellation before spawn.
- Python compilation and ZIP integrity verified at packaging.
- No native VieNeu model, real RAM/RTF improvement, Windows GUI/frozen package, full suite acceptance claimed. No new mandatory dependencies. No new speed/quality policy. Worker opt-in not added: source GUI uses isolated path by default; frozen GUI retains direct path.
