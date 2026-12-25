# RC50 — Core Workflow Reliability
Base: RC49. Python target 3.11, Windows 11 CPU only. No added dependencies.
- ASR audio extraction: snapshot source identity, reject publication if source changes, create target parent.
- Video OCR: source identity v3 cache key; check before returning cached or new result; never save mixed-source samples; bound prepaid bookkeeping to current batch. Old OCR checkpoints intentionally invalidated.
- Speaker labels: reject nonfinite/out-of-range confidence. Sherpa worker skips nonfinite timestamps. No change to clustering thresholds.
- Dubbing: cancellation before service import; preflight timing also without target video, prior to synthesis. No change to fitting modes.
- Local translation: pre-cancel before engine initialization. Existing test updated to expect no engine opened; empty-output cleanup test unchanged.
- Video encoder: report missing video stream and honor cancellation after probe.
- TaskRunner: InterruptedError classified as cancelled; heartbeat retries on errors.
- Resource monitoring: handle psutil errors without crashing.
- Music: small change to lyric split threshold based on longest segment; prior features retained. No new engine.
- Tests: 110 targeted tests; see TEST_RESULTS_RC50.txt. Python 3.13 Linux runtime, Python 3.11 grammar checked for 136 source files. Not a full test suite; no Windows Qt or actual AI model inference certified.
- Remaining: accuracy benchmarks using real speech and reference captions, model lifecycle scheduling, OCR removal algorithm performance, timeline/preview GUI, full portable verification, music continuation. No claimed speed or accuracy gains without measurement.
