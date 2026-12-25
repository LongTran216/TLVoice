# RC762 – Adaptive Speaker Evidence

Base RC761. Existing persistent Sherpa result and exact waveform embedding caches are retained. Their identity functions now use the existing bounded in-process digest memo (RC756), including the actual NTFS change token where supported. The embedding session signature now uses the same decoded-audio signature, enabling shared model hashes and improving Windows change detection on supported filesystems. No new dependencies or models. Cache keys still include original content hashes; result cache additionally includes application version, so RC761 result entries are not automatically reused by RC762. Unsupported change-token filesystems still hash on every identity request; do not claim strong in-session mutation detection there. No new cross-process hash sharing. No change in diarization algorithm, inference thresholds or model calls on existing cache hits.

## Benchmark
Five fresh directories per variant, synthetic 16 MiB segmentation and 16 MiB embedding files and 60 s PCM WAV. Two result identity requests plus one embedding cache initialization. Baseline emulates RC761 full hash calls (not an end-to-end execution of old release); candidate uses RC762 memo. Median 96.155 vs 44.788 ms; 7 vs 3 full reads; 87,726,168 vs 35,474,476 logical bytes. Not physical disk traffic or AI inference benchmark.

## Verification
See rc762_regression.log and rc762_digest_benchmark.log. Targeted regression 300 passed, 1 skipped. No full regression, actual Sherpa model inference, Windows 11 or Qt/DPI acceptance. Source ZIP only.
