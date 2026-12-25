# RC507 – Streaming Clause Recovery

- Use RC506 private owned PCM normalization for clause synthesis: no duplicate raw WAV on compatible unity-speed input.
- Share exact-zero edge-bound detection with existing trim API. Stream the retained sample interval directly into the combined candidate instead of writing and rereading a trimmed intermediate WAV. Retain 40 ms edge guards and 80 ms inter-clause silence. Preserve existing acceptance threshold, validation, fallback, cancellation, and original audio.
- Three new tests: sample equality with legacy trim, cancellation after synthesis, multi-block boundary scan. Expanded suite includes legacy clause recovery and audio intelligence tests.
- Benchmark: 20 two-clause recoveries, synthetic 10-second mono PCM at 24 kHz per clause (1 s zeros, 8 s signal, 1 s zeros), 7 runs per version, median seconds RC506 0.287981 vs RC507 0.148741. Mock synthesis writes WAV; includes candidate generation and validation but not real TTS inference. Final raw and trim intermediate sizes 19,201,760 + 15,515,360 bytes in RC506, zero in RC507. Normalized and final WAV remain. Linux only; not a full dubbing benchmark. No new model/dependency.
- Remaining: actual SDK inference, Windows acceptance, global mixer and checkpoint performance, model verification cost, overlapping speech, other experimental features. No claim of production readiness.
