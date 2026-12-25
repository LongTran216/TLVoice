# RC825 – Intelligent Inference Director
Base: RC824. Packed recognition now rejects inconsistent supplied word evidence before projection, records invalid_word_rows, and does not cache malformed word evidence. Old packed and projected-region keys are bypassed (new v2 keys); deep/independent checkpoint keys unchanged. Valid segment-only results remain supported. Rejected targets remain eligible for later recovery. This is a quality/integrity change, not demonstrated inference speedup; rechecking old packed caches may increase first-run work. No new dependencies.

Linux Python 3.13.5; 8 new tests, targeted regression results below. No actual model, Windows Qt/DPI or full-suite acceptance.

........................................................................ [ 20%]
..s..................................................................... [ 41%]
........................................................................ [ 61%]
........................................................................ [ 82%]
...............................................................          [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_rc665_review_workspace.py:40: could not import 'PySide6': No module named 'PySide6'
350 passed, 1 skipped in 8.78s
