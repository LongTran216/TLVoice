# RC158 – Validation

- Base: RC157 source ZIP.
- Selected regression: 192 passed, 0 failed. RC140–RC158, dubbing safety/refit/duration, fusion/reconstruction and group timing.
- Actual FFmpeg on synthetic audio: RC155 regression scenario now passes with peak tempo 1.9617× observed in first run (old assertion expected >2.4×); output 85,920 frames at 24 kHz, no overlap per safety checks. Updated regression asserts peak <2.4×, original subtitle starts intact, bounded shifts and verified timing metadata.
- RC157 2.23 s / 0.60 s case retained; real FFmpeg, synthetic audio, not a VieNeu inference test.
- No full test suite, no real model benchmark, no Windows GUI verification. No new dependencies.
- Remaining: all-path timing consolidation, cross-project evidence cache, duration-aware translation, additional selective forced alignment and worker isolation.
