# RC500 – Production hardening (partial candidate, not production-certified)
Base RC499. No new models or dependencies.

## Changes
- Shared VAD evidence accepts optional cancellation. Speech-first, gap scanning and dynamic visual confirmation now forward the existing cancellation token. A waiting striped-lock caller checks cancellation every 100 ms, and cancellation before or after inference prevents publishing a canceled result. An independent owner remains unaffected. Native VAD itself is synchronous and cannot be interrupted by this change; the voice classifier's SpeechGate does not forward a token.
- Recognition benchmark suite explicitly binds the selected installation, including the default current root, instead of inheriting stale VNVOICE_BENCHMARK_ROOT or VNVOICE_PORTABLE_ROOT. Explicit --target behavior is preserved.
- Suite comparison rejects repeated resolved report paths within one suite so identical reports cannot be counted as independent repetitions merely by relabeling jobs. This does not prove independence of copied report contents.

## Evidence
Five new tests; expanded regression 935 passed. Source and script compilation passed. The earlier full collection found 4694 tests before the fifth new test was added. Full pytest invocation with isolated data and offline flags was stopped by a 15-second execution timeout (exit 124), without a completed summary. No full suite pass is claimed. No real model inference, Windows GUI, portable binary or measured real-world improvement is certified.

## Windows follow-up
Run VERIFY_PRODUCTION.bat --output <new-directory> --tests --test-shard-size 40. For explicit local TTS/ASR/Sherpa smoke add --models --speech <speech.wav> --model small. Run BENCHMARK_SUITE.bat on matching independently annotated clips for A/B recognition; use AUDIT_SPEAKER_IDENTITY.bat with independent labels and applied snapshot for speaker quality. Existing production probe is not a comprehensive quality certification. Translation, TTS, story quality, overlap separation, actual RAM/timing and GUI redesign remain open. No automated activation of experimental features.
