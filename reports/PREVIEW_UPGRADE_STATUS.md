# RC7 development snapshot (not a release candidate)
Base: RC6.5 SSL Fix source. Version identifiers intentionally unchanged.

Implemented: narration waveform viewport sampling in ProTimeline, using existing worker and memory cache; configured FFmpeg discovery for preview; missing FFmpeg and non-positive duration handling; bounded waveform bins; 120-second PCM extraction watchdog. Existing requirements and backlog preserved.

Verification: Python compileall passed; original suite 396 passed, 1 skipped (Linux, 23.20s). See preview_tests.log for added regression tests. Qt/PySide6 unavailable; GUI wiring not runtime verified. Windows installer, real models and full RC7 scope not accepted. Running preview cancellation, persistent cache, track controls, mixer, inspector, restoration, and prior pending requirements remain open. Do not distribute as completed RC7.
