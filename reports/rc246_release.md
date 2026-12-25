# RC246 – Adaptive Acoustic Intelligence
Base: VNVoice RC245 Smart Dialogue Inspector source archive.

## Implemented
- Correct RMS tail accounting and clipping priority; reject non-mono acoustic profiles.
- Alternate recovery view chooses original conservative gain for quiet in-band PCM or existing speech-band filtering. On the filtered view, bounded local gain may boost sustained quiet patches in mixed-level audio, with 250 ms blocks, neighboring peak protection, interpolated gain and a 2x cap. No source separation; no additional VAD call. Applied to gap VAD recovery and the empty local ASR retry. No changes to original audio or sample count.
- Gap scan reports primary and alternate VAD spans and routing counts separately. Automatic recognition report separates initial speech evidence and Sherpa evidence. Existing timeline combined display remains unchanged. New recognition checkpoint identity prevents stale reuse of changed preprocessing.
- Version and Portable build names updated. No new dependencies.
- Updated four obsolete regression assertions/fixtures from RC242/243: desktop list contains five choices while eight internal modes remain supported, and Sherpa preflight fixture now supplies the classifier variant selector and compatible mock. The original model preflight checks remain enforced.

## Verification
- Final 21-group regression: 418 test files, 2647 cases, 2640 passed, 0 failures/errors, 7 skipped. JUnit XML, logs, per-group JSON and summary in `reports/rc246_regression/`.
- Final selected run: 107 passed including 7 newly added acoustic tests. Python compileall passed. Initial regression (before final changes) recorded 2634 passed, four obsolete-test failures and seven skipped; retained separately for transparency.
- FFmpeg decoded the supplied 527-second MP4. Tested 90 windows in 82 uncaptioned/placeholder gaps totaling 307.851 seconds (not confirmed speech). 76 used speech-band, 14 used speech-band with local gain (54.29 seconds of windows, not exact duration of boosted samples). Preprocessing median 0.214776 s old vs 0.263124 s new, 5 trials, not ASR time. Preserved sample counts. See `rc246_sample_acoustic.json`.

## Limits
Linux/Python 3.13.5; PySide6, ONNX Runtime, Faster-Whisper and Sherpa unavailable. No real-model ASR, VAD or diarization accuracy evaluation, no Windows GUI/DPI or Portable execution acceptance. No claim of improved WER/DER, source separation or automatic multi-speaker subtitle splitting. Q8 v2 remains experimental; no new speaker model. Separate evidence is report-level only, not independent GUI tracks. Audio/visual restoration and other earlier unimplemented scope remain outstanding. This is a regression-verified source candidate, not a fully accepted Windows release.
