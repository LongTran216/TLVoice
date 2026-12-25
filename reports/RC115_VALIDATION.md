# RC115 – Shared PCM & Dubbing Safety

Base: RC114. Shared opt-in 16 kHz mono PCM cache now serves ASR, independent emotion review, and dubbing prosody/emotion. Video Editor uses the existing ASR resume toggle; batch shares its ASR checkpoint directory. Cache remains bounded to 256 MiB/16 entries per directory (entry limit 128 MiB); recovered audio is not cached. FFmpeg signature checked on cache hit. No new dependencies.

Unaligned dubbing review flags overlapping measured or estimated audio intervals, including nested overlaps, and displays overlap milliseconds in the GUI. Explicitly unaligned render continues to permit overlap; aligned modes retain existing fitting checks. No new timing algorithm or automatic truncation.

45 focused tests passed, including three new tests, real FFmpeg PCM cache and media audit tests, simulated model emotion reuse. No full regression or Windows GUI/inference validation. Shared cache does not cover separate diarization/mixer/preview decoders; no performance benchmark. Timeline group dragging, independent bilingual tracks, full Adaptive Dubbing, casting, project state and resource optimization remain outstanding.
