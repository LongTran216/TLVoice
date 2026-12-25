# RC709 – System Stabilization

- Reproduced RC102 `test_source_full_width_and_subtitle_order`: obsolete grid-layout assertion no longer matches the adaptive QFormLayout. Updated test to require both X/Y rows and wrapping; no UI behavior changed.
- Production director now invalidates all changed ancestor branches in one pre-execution dependency check, rather than stopping at the first changed ancestor. Independent branches remain reusable.
- If an existing stage output cannot be signed (e.g. locked file), invalidate its checkpoint and descendants, persist, and stop without running the action. Added two behavioral regression tests.
- Targeted run: 56 passed. Expanded run: 136 passed (overlapping groups), including RC100–119 tests present, RC701–709, RC649 and production tests. Linux Python 3.13.5, Qt offscreen. Full suite and Windows Python 3.11/model benchmarks not verified.
- No new dependencies or models. Source-only package.
