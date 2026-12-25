# VNVoice Studio 18.0.6rc24 — Smart Subtitle & Dubbing Alignment

## Scope and base
Built from `VNVoice_18_Cross_Language_Prosody_Source.zip` (18.0.6rc23). No additional dependencies, no replacement of existing AI engines or voice caches.

## Dubbing timing
- Safe mode continues to enforce 1.30x fitting speed. GUI displays the actual Safe ceiling; the custom mode defaults to 1.50x, with 0.05x increments. Off/strict modes hide the custom-limit field. Dubbing controls use separate rows and the existing painted checkmark control.
- For a cue that would need excessive fitting, the engine attempts to trim only exactly-zero PCM samples at its beginning and end, retaining up to 40 ms of available padding on each side. Internal pauses and nonzero samples are unchanged. The cached original normalized audio remains unchanged.
- Duration review synthesizes or retrieves every valid cue, measures normalized WAV durations, attempts the same edge-padding recovery, and returns per-row measurements and estimated fitting speed without publishing a narration track. A GUI report lets the user jump to a problematic original table row. It records the estimate separately from verified render results.
- All speed-limit conflicts after preparation are reported together (first 20 details plus total count). Actual fitting overrun diagnostics also accumulate across cues. Valid TTS checkpoints remain reusable; no incomplete track or overwritten output is published when fitting is unresolved. Invalid timeline geometry or unrelated synthesis/FFmpeg errors may still stop execution early.
- The 4.07s/2.91s example is recoverable within Safe mode if enough zero padding is present; approximately 287 ms must be removed from 4.07s to reach the mathematical 1.30x ceiling, with additional allowance sometimes needed for FFmpeg output length. A synthetic WAV with removable padding was tested; a continuous overlong waveform correctly failed and preserved the previous destination. This is not a measurement of the user's actual audio.
- No automatic semantic shortening, arbitrary speech truncation, or silent increase of Safe ceiling. Use custom mode if a higher fitting speed is acceptable. Existing optional source dynamics/prosody processing remains available.

## Subtitle timing
- Translation captures one-to-one source/translated cue association. The local session saves source text and source media identity; restore checks the media signature and exact cue/timecode pairing.
- A manual `Liên kết phụ đề gốc…` action accepts a corresponding original subtitle file with the same cue count, order and exact timings after user confirmation.
- Speech alignment uses the linked original text and source language when available, retains translated content, guards against stale source/rows/locks, and reports the actual applied count. It still requires a Whisper word-timestamp engine, not Paraformer/SenseVoice region timestamps. Exact match, ±2.5 s search, 120 ms adjustment threshold and neighboring-cue safeguards are retained. No semantic matching guarantee; an imported translation without a corresponding original cannot reliably use text matching. Manual edits and undo/redo may invalidate a source association; relink if necessary.
- `Sửa chồng lấn nhỏ…` proposes shortening a previous subtitle by at most 150 ms, leaving at least 500 ms displayed. Locked rows, equal starts, invalid or unsorted cues are not automatically repaired. User confirmation is required. The batch uses existing undo/redo, updates the timeline and records before/after structural warning counts; it is not acoustic alignment.

## Validation
- 44 targeted tests passed, including real FFmpeg and synthetic WAV recovery, review/cache reuse, source link serialization, stale source rejection, overlap repair, aggregate fit failures, history and prosody regression.
- Full regression on final code: 756 passed, 1 skipped, 38.13s, exit 0. See `SMART_SUBTITLE_DUBBING_RC24_TESTS.txt`.
- Python compilation passed. No PySide6 in test runtime: native Windows Qt/DPI and real VieNeu/Whisper inference remain unverified. No new empirical CER/DER/timecode corpus result, no semantic shortening or automatic re-synthesis of long dialogue added. Other documented backlog and clean-machine portable release gates remain open.
