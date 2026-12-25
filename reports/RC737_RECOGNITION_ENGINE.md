# RC737 – Recognition Engine Optimization

Scope: adaptive coverage audit in coverage_asr.py; not a replacement of Faster-Whisper.
- Reuse immutable raw PCM bytes for one exact window per WAV reader, at most 25 seconds per reader (4 MB across 3 mono + 1 stereo readers). No reuse across readers or sample ranges. Nonadaptive mode does not cache. PCM sources are assumed stable during an audit as before.
- Reuse the mono float array between stereo routing and background profiling; select the stereo channel before float conversion. Validate exact byte count on all reads, including acoustic routing.
- Telemetry: pcm_reads, pcm_read_hits, pcm_bytes_avoided count helper reads and hits, excluding silence prechecks and avoided mono conversion. No changed checkpoint identity, inference parameters, acceptance thresholds or model dependencies.
- Deterministic one-second stereo fallback test with four mocked ASR calls: 3 reads, 3 cache hits, 160000 bytes avoided by cache, plus one eliminated 32000-byte mono read. Previous code path has 7 reads (320000 bytes), new 3 (128000 bytes); this is a code-path count, not disk I/O or wall-clock speed benchmark. All 4 input arrays match expected PCM transformations exactly.
- 165 targeted regression tests passed. Linux environment; no real ASR benchmark, full-suite or Windows/DPI acceptance. Source ZIP only.
