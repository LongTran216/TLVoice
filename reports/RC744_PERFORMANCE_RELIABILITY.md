# RC744 – Performance & Reliability

Base: RC743. No new model or dependency. StageDirector commits ETA metadata with the validated output snapshot; reused stages retain their verification snapshot. Backup-first atomic writes and pre-action invalidation remain unchanged. Secondary checkpoint save exceptions are attached as notes to the original exception rather than replacing it (Python 3.11+).

## Evidence
Synthetic 2-second FFmpeg workflow, supplied SRT, no dubbing: four executed stages; RC743 code path 28 individual manifest writes (14 pairs), RC744 measured 20 (10 pairs), 28.57% fewer writes. Reused workflow: 12 writes, unchanged. Both final manifests byte-identical; all four ETA records present. Actual elapsed-time speedup not measured. Failure injection checks original exception and note. Targeted regression: 265 passed in 18.48s, including four new tests. No Windows, Qt or real model inference validation; source ZIP only. This change does not address all outstanding application performance or reliability issues.
