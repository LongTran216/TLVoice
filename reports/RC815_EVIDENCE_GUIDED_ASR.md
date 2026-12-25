RC815 based on RC814. The deep recovery queue previously never reached raw checkpoint evidence if the primary context was missing and budget admission failed. Schedule a cache-only fallback after primary work; reuse only the same context/language/decoder key with existing checksum and projection validation. Cache misses do not trigger inference. Primary deferrals remain counted separately; remaining gaps are recomputed from actual accepted proposals. Tests: 114 passed in 3.30s on Linux Python 3.13.5, including 8 new tests. Synthetic PCM and mock model; no real speech benchmark, full application regression, Windows or DPI acceptance. No new dependency or model.

........................................................................ [ 63%]
..........................................                               [100%]
114 passed in 3.30s
