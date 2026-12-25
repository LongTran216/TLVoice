# RC522 — Interactive Speaker Workspace
Based on RC521. Adds stage-specific progress, unknown-progress state, speaker-only cancel button, queue busy guards and label-column-specific metric refresh. Preserves manual experimental review and existing models.

Validation: 24 focused tests passed in prior run; final regression `PYTHONPATH=src:. pytest -q tests/test_rc4*.py tests/test_rc5*.py` 1030 passed, 2 skipped. Python compileall passed. No PySide6 available; Windows GUI, DPI, real inference and full suite not validated. Progress is stage-specific, not a total-task percentage. Cancellation is cooperative, not guaranteed instantaneous. No new dependencies or models.
