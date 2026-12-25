# 18.0.6rc9 — Mastering & Inspector Safety
Base: 18.0.6rc8. Scope: duration-aware offline mastering, shared video Mixer Pro controls, Inspector metadata preservation, bounded CPU threads.

Validation: 38 targeted tests passed on Linux (6.32 seconds), including real FFmpeg WAV and MP4 outputs, duration-limited fade with ducking on/off, invalid duration protection, existing mixer, timeline, manual timing, runtime and Clone regressions. PySide6 unavailable: GUI behavior not executed. No new dependencies or models. True realtime PCM mastering is not implemented; existing Qt gain/mute/solo preview remains independent. No real AI inference or Windows/portable acceptance. All other unresolved requirements remain in docs/BACKLOG.md.
