# RC797 — Intelligent Audio Mixing

- Optional background audio, volume, repeat, fade in/out and sidechain compression. FFmpeg mixes directly to AAC with a limiter; no additional combined PCM file. Preview fades at the preview endpoint. No music loop crossfade; ducking is signal-level based, not speech recognition.
- Chapter WAV uses RF64 auto; validates ds64, PCM format and payload size. Tested real small RF64 and sparse header beyond 4 GiB, not full large-file encode/decode. Cache key changes because RF64 mux argument changes.
- Actual FFmpeg 7.1.5 synthetic 4-second sample: music amplitude during narration 0.01534 vs 0.19985 without ducking, recovery 0.19985; -22.30 dB. Fade and voice amplitude verified, stereo/multi-chapter preview checked.
- 10 tests passed (14.46s); 12 separate UI logic tests passed (0.57s). Extended regression timed out; partial log retained and not counted. Python compile passed for modified modules. No Windows Qt visual acceptance, long audiobook benchmark, or full regression. No new models or dependencies.
- Existing cache concurrency and full mux checkpoint limitations remain. This is a source release candidate, not bundled runtime.
