# RC747 – Unified Recognition Pipeline

Base: RC746. Contextual coverage audit now tracks the maximum end of each group instead of the last interval end. Nested targets no longer shrink the group or create artificial splits. Identical intervals are grouped once and every original caption is audited separately; selective deferral requires all captions to qualify and none to have a VAD-supported internal gap. Original captions remain unchanged. Existing suspicious-row checks and inference policies remain unchanged.

Example targets (0,10), (1,2), (8,9): old grouping produces two windows [0,2.35] and [7.65,9.35], new grouping one [0,10.35]. This avoids two contextual decode calls (four to two), but processes more audio to actually cover the outer interval; no speedup claim. Duplicate interval regression verifies two simulated inference calls and separate original-text comparisons.

Tests: 131 passed in 6.34s (4 new tests). Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_rc747* tests/test_rc12[1-9]* tests/test_rc14[1-9]* tests/test_rc720* tests/test_rc727* tests/test_rc737* --disable-warnings. No Windows/model benchmark or full suite rerun. No new dependencies. Source ZIP only.
