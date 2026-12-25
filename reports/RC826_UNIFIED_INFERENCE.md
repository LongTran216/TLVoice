# RC826 – Unified Adaptive Inference Engine
Base: RC825. Shared structural word evidence validator for packed recognition, deep recovery and cue content review. Content review accepts missing probability but rejects invalid supplied probability; recovery requires probability. No word evidence remains a supported segment-only case. Reject inconsistent deep context checkpoints on save and load (including raw fallback). All rows of a context must satisfy the structural gate for persistent cache reuse; one malformed row can require re-decoding that context on a later run. Valid rows in a fresh mixed context can still be projected. Existing projected region cache contracts are unchanged. This is a correctness and consistency change, not a demonstrated acceleration. No changes to decode budgets, model configuration or dependencies.

Tests: Linux Python 3.13.5; 8 new cases; PCM fixtures and mock models. No full-suite, actual ASR model, Windows or DPI acceptance.

........................................................................ [ 35%]
........................................................................ [ 71%]
.........................................s................               [100%]
201 passed, 1 skipped in 16.54s
