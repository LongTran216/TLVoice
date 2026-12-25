# RC714 – Autonomous Dubbing Integrity

Base: RC713. Changed subtitle_dubbing.py, version and tests.

- Validate actual post-fit audio format, positive capacity and nonempty frames before mixing.
- Track actual sample intervals to reject overlap outside explicit off mode.
- Accumulate per-cue peak in the existing mixing loop; reject silent clips using the existing 0.0001 threshold. No extra full-file read or inference.
- Check non-PCM16 overflow tails in float64 rather than quantizing to int16, avoiding false zero tails.
- Check output WAV format, mono, sample rate, PCM16 and exact frame count before atomic replacement.
- No change to default natural alignment, speed limits, model or dependencies. Explicit off mode still allows overlaps.

Validation: Linux Python 3.13.5; 19 focused tests including 6 new cases (not disjoint from wider run); 102 tests in dubbing regression selection, all passed. Synthetic audio and mocked synthesis; no real VieNeu inference, Windows GUI, full suite, or measured performance benchmark. No automatic regeneration on invalid post-fit audio; fail safely and retain existing output. Actual sample overlap guard is defensive, not evidence of improved speaker accuracy.
