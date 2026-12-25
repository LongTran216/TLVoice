# RC319 – Intelligent Voice & Workspace (limited source candidate)
Base: RC318. No new dependencies or models.

- Audio Mixer: reject source/output hardlink aliases, reject incomplete-media diagnostics from ffprobe and both FFmpeg processing stages using shared bounded full-log inspection. Keep old output on failure; no mastering algorithm changes.
- Optional narration content cache: deeply nested malformed metadata becomes cache miss, allowing reconstruction; skip directly linked cache roots (junction detection when supported by Python). Existing key and checksum verification retained. No change to VieNeu inference or RC282 dubbing.
- Preview ducking: vectorize complete RMS windows within each existing bounded block, preserve final partial window and float64 mean / float32 envelope. Tested exact output equality at 8 kHz mono, 44.1 kHz stereo and 11.025 kHz three channels.

Benchmark: 60-second synthetic stereo 48 kHz float WAV, five runs per version, identical envelope arrays. Median RC318 0.014835956 s, RC319 0.008725244 s (41.19% reduction). Includes reading WAV, excludes Qt and model inference. Local Linux environment only. No claim of increased TTS synthesis speed.

Verification: 95 selected tests passed in 7.82 s, including seven new parametrized cases; actual FFmpeg mixer tests, truncated AAC/M4A, cache recovery, preview envelope equivalence. 801 Python files parsed. Full regression, Windows GUI/DPI, Portable Offline, native AI model inference and quality metrics not verified. Prior backlog RC311–318 retained: recognition accuracy, global story reasoning, TTS performance, resource scheduling, Inspector/typography, encoder, music. No claim of complete planned RC319 or production readiness.
