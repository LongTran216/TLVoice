# RC822 – Adaptive Recognition Orchestrator
Base: RC821. Scope: automatic subtitle completion priority-content stage. Manual priority review and mixed-review paths retain existing one-batch behavior. First automatic dispatch explicitly asks consent for up to 3 groups; later groups omit the redundant dispatch confirmation, not the content review modal. Each group remains limited to 32 cues and 120 seconds of planned context-inclusive audio, therefore at most 96 cue attempts / 360 seconds per uninterrupted automatic content stage; this is an input budget, not a wall-clock bound. Only repeat when eligible count strictly decreases and cue state, pipeline key, speech spans and locks remain unchanged. A cue classified unknown counts as attempted, not verified. Existing partial-result or rejected-review callback does not advance. Changed state stops multi-group continuation conservatively. Duplicate callbacks ignored. The session counter is intentionally not persisted; an explicit resumed session has a fresh allowance and reuses compatible evidence. No evidence epoch, ASR model, thresholds, or dependencies changed.

## Integration scenario
100 nonoverlapping one-second cues, simulated successful matching evidence for each group: RC821 visits 32 in a single explicit session; RC822 visits up to 96 across three groups, 4 remain eligible. This is a dispatcher test with mocked workers, not an actual recognition accuracy or throughput benchmark. With no progress, changed state, rejection or insufficient results the automatic series stops early. Existing review acceptance and checkpoint behavior remains in place. Full regression and Windows 11 / Qt / DPI / real-model acceptance not completed.

## Test results
Linux Python 3.13.5. Command: `PYTHONPATH=src pytest -q -rs tests/test_rc65[0-9]*.py tests/test_rc66[0-9]*.py tests/test_rc70[0-9]*.py tests/test_rc81[0-9]*.py tests/test_rc82[012]*.py`

```
........................................................................ [ 30%]
..s..................................................................... [ 60%]
........................................................................ [ 90%]
.......................                                                  [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_rc665_review_workspace.py:40: could not import 'PySide6': No module named 'PySide6'
238 passed, 1 skipped in 6.26s
```
