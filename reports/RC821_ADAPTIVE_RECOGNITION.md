# RC821 – Adaptive Recognition Strategy
Base: RC820. Scope: priority content review, not main ASR or full manual review. On a cache miss, fixed-language review windows containing only exact digital zero skip inference and return an empty result for the cue, classified unknown by the existing evidence layer. No synthetic ASR checkpoint is saved. Cached valid raw ASR data is still read before the shortcut. One nonzero sample retains the normal inference path. In synthetic PCM tests, two one-second windows (zero and one nonzero sample respectively) required two model calls in the old path and one with the shortcut; this is a model-call comparison with a mock, not a latency benchmark. Supplied token streams now require consistent text, finite ordered non-overlapping word times even for wholly contained segments; uncertain cues remain unknown. Old content evidence is invalidated by epoch (also changes scope of related pipeline caches); compatible raw ASR checkpoints can still be used. Duplicate/foreign callbacks fail before pruning. Context-aware text is assembled once. More conservative extraction can increase unknown results. No new dependencies or models. No automatic multi-batch continuation or new acoustic classifier. Full regression, actual AI models and Windows 11/DPI not validated; Linux Python 3.13.5 target tests only.

Targeted test output:
```
........................................................................ [ 43%]
........................................................................ [ 86%]
......................                                                   [100%]
166 passed in 4.22s
```
