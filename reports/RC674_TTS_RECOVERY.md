# RC674 – TTS Recovery & Recognition Evidence

- Empty/None TTS output: one bounded reload/retry of the same request; no retry for nonempty invalid output or low memory. Existing output preserved on failure.
- Long synthesis reports failed segment and avoids repeating exhausted engine retry.
- Recovery scheduling partitions candidate windows into bounded batches (12 windows / 45 s target per batch). First batch used by mixed collection; remaining batches explicitly reported and report persisted with checkpoint. No automatic execution or per-window completion tracking for remaining batches.
- 24 targeted tests passed on Linux/Python 3.13.5, mock SDK; Windows 11/Python 3.11, live VieNeu inference and real ASR accuracy not verified.
- No new dependencies/models. This is source ZIP, not bundled models/runtime.
