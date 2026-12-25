# RC823 – Intelligent Acoustic Strategy
Base: RC822. Changes: deep_gap_recovery.py validates supplied word evidence before whole-segment projection, reuses validated word fields for partial projection, and avoids a waveform comparison when sequential budget cannot admit the raw retry. Existing checkpoint lookup, model options and admission policy remain unchanged. New diagnostic: raw_distinct_checks_avoided. No evidence format or dependency changes. Previously accepted subtitles are not retroactively changed. Stricter projection may leave additional unresolved regions, requiring review. No claim of improved real-model recognition accuracy or throughput.

## Tests
Linux, Python 3.13.5. Seven new cases: four malformed word-evidence variants, valid and segment-only evidence, exhausted budget comparison avoidance, raw checkpoint reuse. Targeted regression command:
`PYTHONPATH=src pytest -q -rs tests/test_rc65[0-9]*.py tests/test_rc66[0-9]*.py tests/test_rc70[0-9]*.py tests/test_rc81[0-9]*.py tests/test_rc82[0-3]*.py tests/test_rc356_deep_recall.py tests/test_rc396_semantic_attribution.py tests/test_rc554_acoustic_recovery.py`

........................................................................ [ 25%]
..s..................................................................... [ 51%]
........................................................................ [ 77%]
.............................................................            [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_rc665_review_workspace.py:40: could not import 'PySide6': No module named 'PySide6'
276 passed, 1 skipped in 7.14s

Full suite, Windows 11/Qt/DPI and actual Faster-Whisper speech benchmark not run. Adaptive acoustic method selection is not newly implemented in RC823.
