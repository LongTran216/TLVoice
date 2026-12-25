# Task workflow review — RC7 development
Base: Lightweight Translation Development. Scope: shared desktop queue, translation and audio output. No new dependency, no model changes.

## Source review and follow-up matrix
| Task | Existing flow / finding | Change or remaining gate |
|---|---|---|
| Long TTS | pipeline.py: keyed chunk cache, WAV validation, atomic final publish | Shared queue reset fix; native inference and merge cancellation still cooperative/limited |
| Single TTS / clone | service.py, engine.py: synchronized VieNeu load and save | Direct writes and voice registration rollback remain open |
| Audiobook | book_jobs.py: chapter manifests and long TTS cache | Removed early cancellation reset; real model QA pending |
| Dialogue / director | studio_sessions.py: turns and chunk cache | Removed early reset in both submission paths |
| OCR PDF | ocr_tools.py: page-at-a-time render and OCR | Progress/cancel not wired yet; page timeout and real Windows OCR pending |
| ASR / alignment | subtitle_ai.py: PCM extraction, offline model preflight, per-segment cancellation | Shared queue guard; cancellable extraction and model QA pending |
| Speaker analysis | speaker_diarization.py, voice_classifier.py: diarization and cue classifier | Explicit cancellation signal for InterruptedError; real model QA pending |
| Gemini | subtitle_ai.py: batches, checkpoint and adaptive retry | Per-batch progress and cancellation, resume checkpoint retained; in-flight HTTP not interrupted |
| Offline translation | local_translation.py: per-cue inference, cleanup | Per-request snapshot protection, explicit cancellation; no mid-cue cancel or resume |
| Dubbing | subtitle_dubbing.py: cue cache, timeline fit, cancellation | Shared queue changes; real TTS quality gate pending |
| Audio postproduction | audio_tools.py: concat/transcode/normalize wrote target directly | Unique same-directory staging, duration verification, atomic publish and input protection |
| Mixer and preview | audio_mixer.py, video_mixer.py: staged mastering/render | Shared queue cancellation display; realtime preview remains open |
| Video export | video_tools.py: staged output and progress | Typed cancellation and early reset removed; queued ASS snapshot file collision remains open |
| Subtitle removal | subtitle_removal.py / removal_pro.py: region processing | Shared queue guard; restoration quality/GUI QA pending |
| Batch / API | media_batch_audit.py, api.py | Desktop shared queue changes only; durable unified task state, API async coordination remain open |
| Model setup | model_manager.py, sherpa_models.py | No dependency changes; real Windows download/inference acceptance remains open |

## Shared lifecycle fixes
- Only FIFO start clears the shared cancellation Event. Previously four submission paths could clear an active cancellation request.
- Worker guard no longer catches its own active-thread rejection.
- Explicit cancellation signal for TaskCancelled, pipeline.Cancelled, InterruptedError. Other errors remain errors. Native calls may still finish before cancellation is observed.
- 100% shown after completion callback succeeds. Translation callback now captures its own source and all cue metadata rather than shared mutable snapshots. Stale results are not applied; generic completion display may still represent processing rather than application.
- Audio staging uses unique temporary directories on destination filesystem, rejects direct source alias paths and preserves existing output on processing/validation failure. Duration check is not a full quality audit.

## Verification
38 targeted tests passed (including six new regression cases). Actual FFmpeg WAV concat exercised; Gemini network and models mocked. Windows Qt, model inference and full workflow acceptance remain unverified. See regression result below.

Full regression: 480 passed, 1 skipped in 34.01 seconds (Linux).
