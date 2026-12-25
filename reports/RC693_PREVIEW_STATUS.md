# RC693 – Preview status and transport separation

Base: RC692 Workspace Repair. No new dependencies or models.
- Moved preview diagnostic label below transport controls, wrapping plain text and hiding when empty.
- Added accessible names to seek/play/volume/caption/fullscreen controls.
- Reset clock to consistent elapsed/total format; diagnostic tooltip belongs to the status label instead of clock.
- Preserved RC692 inspector, recovery dialog and audio-button changes.
- Regression: 25 passed, 2 skipped (Qt unavailable), including RC690–693 and preview interaction/session tests. Initial six failures from additional tooltip calls on minimal mock fields were resolved by avoiding redundant calls.
- Actual Qt/Windows DPI geometry, full suite, timeline redesign and recognition benchmarks remain unverified. No ASR/TTS changes.
