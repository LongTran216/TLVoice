# RC677 – Adaptive Recovery Retry Director

- One bounded deep recovery pass after the original balanced schedule.
- Targets are the union of uncovered proposal intervals >=100 ms, not proven speech.
- Retry boundary and cursor persist in mixed checkpoint; original schedule prefix remains checked.
- Original ledger excludes duplicate retry targets. Existing proposals remain unapproved.
- No new models or dependencies.
- 32 selected regression tests passed in 1.63 s on Linux/Python 3.13; real ASR, Windows Qt and full suite not tested.
- No per-region actual inference checkpoint; no independent hallucination verification; retry may reuse existing cache and may be deferred by internal budget. No guarantee of accuracy or speed improvement.
