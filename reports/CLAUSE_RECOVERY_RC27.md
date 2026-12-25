# RC27 — Clause Recovery & Startup Resilience
Base: RC26 FFmpeg Filter Hotfix.

Safe/custom mode only: after existing digital edge and pause recovery, attempt one alternative synthesis consisting of 2–4 explicit punctuation-separated clauses (max 500 characters; minimum 4 chars per clause; numeric comma/colon guarded). Retain exact concatenation of input strings, no paraphrase. Normalize each fragment, trim only digital zeros, join with 80 ms silence. Candidate must validate and improve duration by more than 40 ms. Existing speed limit and final measured fit still apply. Ordinary synthesis errors retain original; cancellation propagates. Alternative cache keyed by original waveform, text, voice, speed, rate and algorithm revision; no claim of model-level semantic validation. GUI review includes recovery status.

Installer searches PATH, bundled tools/uv, user local/cargo, and WinGet locations. Existing launcher uses venv directly and prioritizes sibling src after updates. Current PowerShell session cannot be externally rewritten; no PowerShell runtime in test environment.

Validation: 30 targeted tests passed, 769 full tests passed, 1 skipped, 38.59 seconds, Python 3.13.5 Linux, FFmpeg 7.1.5. Compileall passed. Real VieNeu inference and Windows/FFmpeg 9.1 not tested. Alternative clauses can sound less natural and may not fit. No semantic shortening, emotion transfer or full backlog closure.
