# RC66 – Dubbing Quality Control

Base: RC65 source archive. Python 3.13.5 Linux; FFmpeg available. 266 selected tests passed; compileall passed. New ASR/TTS tests use mocks and synthetic WAV; no Windows Qt or AI inference validation.

Opt-in Vietnamese Whisper transcript review operates on normalized cue audio before timing recovery. CER > 15% or empty recognized text is flagged, not a confirmed TTS error. Existing timing checks remain independent. JSON export and quality log available. The backend retry accepts only a shorter/equal candidate with better CER from the same reviewer model and nonempty recognized text; at most 20 candidates, one per cue; original cache untouched. Retry is not exposed in GUI and candidate audio is not persisted to final render. Remaining: integrated retry acceptance and final audio review, per-cue A/B audition, duration-aware translation, final mix verification, batch/API integration, Windows acceptance.
