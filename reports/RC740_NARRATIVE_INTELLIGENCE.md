# RC740 – Narrative Intelligence
Baseline: RC739.

- Added shared `mask_quoted_evidence` in `story_structure.py`, preserving character offsets and line breaks. Quoted punctuation cannot manufacture independent narration clauses. Non-whitespace sentinel prevents false joins across quotes. Unclosed quotes are quarantined to physical line end; explicitly introduced multiline quotes use existing quote recovery.
- Applied to `story_scene_state.py` movement and scene reset extraction and `story_address.py` relationship facts and scene reset extraction. Actual narration after a clear boundary remains available. Original story text and segmentation are unchanged.
- Conservative policy: ambiguous mixed quoted/narrative clauses may be skipped; unsupported multiline quote forms and other narrative heuristics remain out of scope. No new model or dependency. No actual audiobook inference, real annotated story accuracy benchmark, full suite or Windows GUI acceptance performed.
- Regression: 806 passed in 10.44s across 71 selected test files matching story parsing and related modules. 9 new parameterized cases. Linux/Python environment, rule-level tests. See rc740_regression.log.
