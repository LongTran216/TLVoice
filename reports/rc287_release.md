# RC287 – Typography Geometry Cache
Base: RC286 Compact Natural Dubbing Typography ZIP.
- Bounded immutable vertical geometry cache, 256 entries; texts over 4096 characters bypass geometry cache. Colors and unrelated effects excluded from geometry key. Existing layout math unchanged.
- Preset sample now uses fitted font size and proportionally scaled column pitch and row spacing.
- Retains natural dubbing modes and signed spacing from RC286.
- Selected tests RC271–287: 111 passed in 3.60s. Startup scope audit: zero unresolved globals; compileall passed.
- Microbenchmark 3000 identical calls, cache cleared per cold call: 190.66 ms cold versus 3.63 ms warm (Linux container; not GUI FPS).
- No new dependencies. Full regression not rerun; Qt Windows and real models not tested. Actual font metrics, vertical karaoke, semantic splitting, audio mixer and runtime resource management remain open. Sample preview is approximate.
