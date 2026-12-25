# RC393 – Adaptive Recognition & Character Identity (partial scope)
- Explicit named voice/apposition evidence from existing identity index; no global family-role guessing; existing conflicts and confirmations protected.
- Clip deep residual targets to PCM duration before planning, preserving existing cues and budgets.
- Real source benchmark (same text, no supplied known names): 404 -> 408 named, 3145 -> 3141 unknown, 24 effects, lossless source. No manually verified gold labels; not accuracy.
- 151 selected regression tests passed; 37 overlapping focused tests passed. Windows/Qt, real ASR and whole-project regression not run. Alias discovery, long dialogue inference, broader adaptive recognition remain incomplete.
- No new dependencies or models. User source and SQLite not included.
