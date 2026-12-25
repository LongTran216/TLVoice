# RC824 – Adaptive Acoustic Recovery Director
Base: RC823. The ranking policy takes the maximum score among at most three target samples, so reaching the theoretical ceiling makes further profiling unnecessary. Scores, selection order, ASR budget and model configuration unchanged. The same-object waveform guard returns false without numerical comparison. This is advisory routing optimization, not new acoustic classification or inference strategy. Skipped samples are no longer read solely for ranking; this is not a full PCM integrity validation. No new dependencies.

## Verification
Linux Python 3.13.5. Five new tests: exhaustive 64 spectral triplets per mode (speech and music), empty/zero score, cancellation, identical waveform. Old 192 sample profiles per mode, new 148 speech / 112 music for these combinations. Actual PCM microbenchmark: 40 groups / 120 seconds synthetic frequency-changing PCM, seven cold-cache runs per version, median 27.897 ms RC823 vs 9.510 ms RC824, identical ranking. Not a speech quality or total ASR benchmark. Script included in scripts/benchmark_rc824_ranking.py, takes original RC823 archive path as positional argument.

Targeted regression command: `PYTHONPATH=src pytest -q -rs tests/test_rc65[0-9]*.py tests/test_rc66[0-9]*.py tests/test_rc70[0-9]*.py tests/test_rc81[0-9]*.py tests/test_rc82[0-4]*.py tests/test_rc356_deep_recall.py tests/test_rc396_semantic_attribution.py tests/test_rc554_acoustic_recovery.py tests/test_rc367_acoustic_priority.py tests/test_rc397_evidence_budget.py tests/test_rc441_shared_recovery_budget.py tests/test_rc473_acoustic_priority.py tests/test_rc474_adaptive_recovery.py tests/test_rc718_adaptive_strategy.py`
........................................................................ [ 22%]
..s..................................................................... [ 44%]
........................................................................ [ 66%]
........................................................................ [ 89%]
...................................                                      [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_rc665_review_workspace.py:40: could not import 'PySide6': No module named 'PySide6'
322 passed, 1 skipped in 8.36s

Full suite, Windows 11/Qt/DPI, real-model benchmark and adaptive acoustic method selection not completed.
