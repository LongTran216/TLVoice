# RC47 – Music Signal Quality & Recovery
Base: RC46. Target unchanged: Windows 11, Python 3.11, CPU-only, 16 GB RAM.
- Native and final WAV signal analysis in 65,536-frame blocks, without whole-track allocation; peak/RMS, near-clipping count, quiet-frame ratio, nonfinite/silent/truncated rejection.
- Final staged WAV is validated before replacing the previous output. Unique staging file names.
- Resume validates cached segment signals and SHA-256, reports restored progress, clears stale error; disk space checked for remaining writes instead of requiring space for all previously stored segments again.
- GUI shows signal metrics and warnings. No fixed total duration/time limit added. Per-segment native limits remain.
- No additional dependencies. Musical continuity, reference audio, stem separation and global scheduling remain pending. Signal metrics are not a musical quality rating.
- Verification: 46 selected tests passed on Linux Python 3.13; 134 source files parsed with Python 3.11 grammar. Windows/Python 3.11 runtime, real ACE-Step inference, Qt UI and full suite not verified.
