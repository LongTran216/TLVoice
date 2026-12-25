# RC1066 – Narrative Understanding Engine 2.1 (source-memory candidate)

Built from Engine 2.0 candidate. No model changes. This is a source integration checkpoint, not a quality-certified Windows release.

## Changes
- Use the existing source-bound identity graph and scoped identity authorizations in Engine 2.0. Both blind phases receive the same source packet; prior model answers are not injected. Local ownership citations are separate from remote name witnesses. The remote route requires a direct anonymous owner anchor and all scoped witnesses, and produces suggestions only.
- Use a source-specific SQLite evidence database (generated from the current source; not a memory of other books). Only earlier same-scene named evidence is retrieved. Raw remote identity excerpts can come from later portions and do not establish current presence.
- Stable provisional label for direct anonymous owner; reject alternative name or description lacking the required bridge. This can abstain on legitimate aliases not supported by the bridge.
- On context preflight failure, retry without optional historical evidence and remote excerpts before splitting; retain local text and explicit identity authorization packet. Count retries. Token fit still depends on real runtime. A policy change invalidates old reply keys.
- `analyze_project` enables the per-chapter evidence DB by default. No automatic promotion of AI proposals into confirmed facts. Cross-document or cross-file chapter identity merging is not implemented. 

## Validation
`VERIFY_RC1066.bat` runs the regression suite. `BENCHMARK_RC1066_ENGINE21_MEMORY.bat "D:\Test(2).zip"` replays reference labels on the real source, comparing retrieval disabled and enabled on the SAME validator; it does not run Qwen. Both modes retain the new local anonymous-owner verification. Labels are assistant-created reference labels, not independently adjudicated. The 35 unknowns from the 89 reference labels yield 22 matches without and 25 with retrieval, 3 direct remote identity links; all 2,660 target rows are planned and traversed. Rule-only unknown count stays 1,860. No claim of higher accuracy. Extra prompt JSON can reach 3,640 characters; actual token and inference costs are unmeasured.

To evaluate model inference on Windows, use `BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 89 --memory-ablation --budget 100`. Compare raw replies, final matches, wrong roles, unknowns, completeness, request counts and sampled RSS. `--plan-only` avoids model calls. Each arm is budgeted separately. This real comparison has not run in this environment (no GGUF/runtime). No GUI/Windows or RAM-peak verification. For production, require independent annotations and held-out passages; don't infer accuracy from unit tests or replayed labels.
