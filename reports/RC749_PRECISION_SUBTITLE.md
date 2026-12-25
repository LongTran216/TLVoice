# RC749 – Precision Subtitle Intelligence

Base: RC748. Modified recovery_alignment.py and subtitle_recovery.py; no additional dependencies/models.

- Preserve min start/max end of all original group members, both at CTC proposal and application. Nested example [500,3500], [1000,2000] retains [500,3500]; CTC [500,2500] rejected.
- Check CTC overlaps against previously inserted cues, as well as the reverse order; reject duplicate ownership even for unchanged text. Exclude already removed fragments from overlap checks.
- Reject invalid timestamp values (negative, noninteger, bool) and invalid replacement indices.
- 11 new test cases; 144 targeted tests passed in 4.75s, including hybrid, timing, recovery and RC747–748 regression. See rc749_regression.log.
- Existing provisional OCR timing policy and inference budgets unchanged. No real ASR/CTC benchmark, full regression, Windows Qt/DPI or offline runtime validation. This is a source candidate, not a complete portable distribution.
