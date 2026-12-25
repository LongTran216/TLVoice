# RC604 – Persistent TTS CPU Calibration

- Save a measured recommendation explicitly with `BENCHMARK_TTS.bat --profile performance --warmup --repeats 3 --suite --thread-sweep --save-calibration`. On next engine initialization the saved ceiling applies automatically if environment identity matches. No automatic model download or startup benchmark.
- Benchmark bypasses saved and environment TTS caps, not CPU/RAM/task admission limits. Reported threads are the SDK configuration, not measured native thread utilization.
- Valid manual `VNVOICE_TTS_CPU_THREADS` overrides saved calibration; invalid or missing saved data falls back to existing policy. A failed/insufficient sweep does not overwrite previous calibration.
- Host/CPU, SDK/ORT versions, engine source hash and VieNeu environment hash bind calibration; this does not establish exact loaded weight identity. Reset with `BENCHMARK_TTS.bat --clear-calibration` and restart.
- 186 selected tests passed (9.08s), including seven new tests using temporary settings and simulated SDK. No additional dependencies/models. No INT8 integration, real model timing/quality, Windows GUI or full regression. Cache experiments unchanged.

