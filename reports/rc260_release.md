# RC260 – Unified Acoustic Runtime

Base: RC259. Version 18.0.6rc260.

## Implemented
- Existing validated decoded PCM cache (ASR) is now reusable in Sherpa (unfiltered path only) and direct cue voice classification. GUI uses the existing ASR resume checkbox; autonomous production uses its job-local ASR checkpoint directory. No new dependency.
- Decoder identity is checked before sharing. Filtered Sherpa, different decoder, disabled cache and recovered AAC retain the legacy path. Cancellation propagates. Source identity checks and cache integrity checks remain in effect.
- WAV to raw PCM is streamed in chunks of up to 1 MiB; no whole-file RAM copy. Additional temporary disk space is needed. Cue timing and classifier/embedding decision policy unchanged.
- Version and Portable names updated.

## Verification
- 144 passed, 1 skipped in 11.18 s (selected regression; includes 5 new tests). Separate production group 22 passed in 4.41 s. No failures in these runs. Groups are reported separately.
- Real FFmpeg: exact equality of classifier inputs, timing and mock predictions on generated stereo WAV; cache decoder called once. Tests cover recovered audio, cancellation, different executable and chunked PCM copy.
- User's 311.868625 s video: three warm-cache comparisons against legacy raw decoding, exact equality of 9,979,796 PCM bytes on every run. Median legacy 0.705106589 s vs shared 0.071284209 s (~9.9x for this preparation only). Includes source hashing, cache restoration and raw copy; excludes initial cache generation and all model inference. See rc260_pcm_benchmark.json.

## Limits / backlog
Full suite, real AI model inference and Windows DPI GUI not verified. Shared PCM not connected to every call site (speaker profile mode, audit CLI and speaker-boundary review still use their previous paths). ASR speaker-first internal WAV decode is unchanged. Disk copies/hash costs remain and cache miss may be slower than direct decode. No claim of improved classification accuracy. Retain RC252 cluster correction as experimental. Independent binary classifier and background separation remain pending. Source ZIP, not bundled Portable executable.
