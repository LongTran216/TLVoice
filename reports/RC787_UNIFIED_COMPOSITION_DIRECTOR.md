# RC787 – Unified Composition Director
- Live caption snapping follows asymmetric portrait safe-area edges and center; landscape keeps previous margin behavior.
- Foreground guides show the same center as snapping. Explicit safe-position batch command uses shared portrait projection for horizontal captions.
- Existing editor history includes global font size; live resize and static layout apply are committed operations. History remains bounded and incompatible external edits invalidate it.
- Updated RC785 AST test harness to supply the history decorator and stale RC277 source assertion to recognize existing frame scaling from RC781.
- Targeted regression: see rc787_regression.log. No Qt interactive Windows/DPI acceptance, no full suite. No free crop drag or live blur added. Font history is not a separate persistent history and direct Inspector changes are not recorded by this change.
