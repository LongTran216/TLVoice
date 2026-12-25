# RC692 – Workspace repair
- Removed source audio audit/normalization buttons from editor only; backend retained.
- Restored full-width session recovery button.
- Replaced duplicate inspector audition/regeneration buttons with explicit save; existing timeline context commands retained. Save and audition are distinct operations.
- Position X/Y on individual rows, wrapping form and horizontal scroll fallback; explicit minimum layout constraint.
- Compact recovery dialog with one selection toolbar, mode row, budget, and non-stretched footer.
- Compact command bar minimum height follows row count at current width.
- Updated two old structural tests to match explicitly requested UI changes.
- 52 passed, 2 skipped (PySide6 unavailable), selected regression suite; no Windows DPI or ASR benchmark.
