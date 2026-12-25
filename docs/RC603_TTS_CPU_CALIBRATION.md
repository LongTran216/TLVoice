# RC603 – TTS CPU Calibration

- Benchmark three Vietnamese text lengths with `BENCHMARK_TTS.bat --profile performance --warmup --repeats 3 --suite --thread-sweep`.
- Recommend only distinct actual CPU thread counts, stable warm runs; prefer fewer threads within 5% of best median RTF. No automatic settings writes.
- Optional `VNVOICE_TTS_CPU_THREADS=1..8` caps only TTS engine; existing CPU/RAM/task policy remains authoritative. Existing cap may restrict benchmark: remove it before sweeping.
- No new dependencies or models. No INT8 integration, real model benchmark, GUI verification or full regression. Cache experiments unchanged.
- Selected regression: 152 passed in 8.45s. Tests use fake SDK; no real speed or quality claims.
