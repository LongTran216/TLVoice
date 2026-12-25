# RC810 – Shared Acoustic Intelligence
Base: RC809. Process-local per-cache-key single-flight for the existing persistent speech map. Same PCM digest, runtime, options, rescue mode and cache root share admission; unrelated keys proceed independently. Waiters poll cancellation every 50 ms; owner failures release the slot; only valid complete evidence is published. Input and runtime rechecked after admission. Six requests yielded one scan in a synthetic test (not a model benchmark). No changes to ASR/VAD thresholds, recovery policy or model dependencies. Version change invalidates old VAD cache keys as before. Cross-process deduplication, Windows GUI/DPI, actual model benchmarks and full regression remain unverified. Additional identity check has overhead; net wall time not measured.

................................................                         [100%]
48 passed in 1.83s
