# 18.0.6rc16 — Adaptive dubbing refit
Base: RC15 ASR Install Hotfix. No new dependencies.
- Preflight impossible or duplicate start times before TTS; keep intentional overlap in off mode and sequential audio-only mode.
- Audit nested overlaps against furthest active end.
- Actual FFmpeg frame count checked against next cue/video boundary. Up to two retries from original normalized audio, respecting safe 1.30x/custom limit; strict mode retains existing unlimited behavior. Validate filtered audio. Reject unresolved audible overflow without replacing output.
- GUI probes selected source duration instead of trusting stale Qt duration; invalid selected source cannot silently become audio-only.
- 44 targeted tests passed (Linux; synthetic WAV, mocked TTS and refit overshoot, existing FFmpeg tests, ASR installer, editor history, naming and mixers). No real AI, native Qt/Windows, or full regression certification. Does not automatically rewrite translations or resolve impossible simultaneous dialogue. All other outstanding gates remain.
