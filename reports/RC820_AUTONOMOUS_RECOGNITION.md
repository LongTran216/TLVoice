# RC820 – Autonomous Recognition Intelligence
Base: RC819. Chronological audit and chronological tie-break replace table-order scoring for content review. Original row indices remain unchanged. All 24 permutations of a four-cue fixture select equivalent intervals with the same two-cue cap. Incomplete result batches now raise before success or checkpoint pruning. The UI fallback preserves returned evidence but does not advance the automatic pipeline for a partial callback. A follow-up session can target the missing cue. No change to ASR model, decoding policy, budget, content approval rules or dependencies. This is scheduling/integrity work, not a demonstrated ASR speed improvement. Automatic continuation of all batches within one session is not implemented. Tests run on Linux Python 3.13.5; target Windows/Python 3.11, real models, entire suite and DPI not validated.

Targeted pytest output:
```
........................................................................ [ 45%]
........................................................................ [ 91%]
.............                                                            [100%]
157 passed in 4.47s
```
