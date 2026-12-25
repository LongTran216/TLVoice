# Clone Workspace & Reference Preparation — 18.0.6rc8
Base: VNVoice_18_Smart_Export_Names_Source.zip (18.0.6rc7).

Implemented:
- Six grouped panels, responsive Qt direction based on actual width and minimum child widths. Existing outer scroll handles short windows. No fixed full-page action button stack.
- Name suggestion from reference filename if blank, metadata, listen/open source folder; transcript editor and UTF-8 TXT import, optional offline Whisper transcription and existing Sherpa verification. An existing transcript is never silently replaced by ASR.
- Inline results, reference stat guard, transcript guard for deep review, disabled action controls during queued tasks, release on failure/cancellation; optional registration confirmation for missing/warning audit and duplicate name. Direct trial remains available before registration to preserve old zero-shot workflow.
- Reference preparation: at most 30 s, bounded gain, trim quiet edge blocks only, 120 ms padding, preserved internal pauses and source. Separate WAV and explicit confirmation before selecting it. This is signal processing, not speech isolation.
- Stage reference copy before enrollment; ordinary model failure preserves old file; rollback on database write failure. Not a crash-safe cross-process DB/filesystem transaction. Library sync skips already registered paths.
- Clone output naming remains automatic; explicit WAV path picker and completed output audition. Signal verification enabled for trial.
- Added Clone geometry checks to existing workspace verification script.

Validation: 53 targeted tests passed (Linux); includes actual synthetic WAV operations and mocked ASR/enrollment. Full suite timeout 25 s (exit 124), progressed past 64% with no reported failure; no final count. No new dependencies. No PySide6 installed here; native Qt layout and DPI not verified. No real model inference, music separation or quality claims. Backlog retained; not a Stable release.
