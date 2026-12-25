# RC812 – Precision Recovery Intelligence
Scope: contextual completeness audit, cancellation integrity. Based on RC811.
- Conflicting normalized views cannot authorize insertion; skip unused comparisons and preserve unverified count for every original row.
- Identical normalized old/candidate text skips comparison; reuse normalized candidate and up to 32 distinct old-text diffs per interval. Copy cached missing-part lists for each report row.
- Check cancellation after exhausting inference generator, before saving a checkpoint (including empty output).
- New report counters: completeness_diff_calls (comparison helper calls), completeness_conflict_skips, completeness_equal_skips, completeness_diff_reused.
- Tests: 109 passed in 7.73 seconds, including six parameterized RC812 cases. Real PCM and mocked inference; not a model speed benchmark. No change to ASR invocation policy, thresholds or audio views. Windows/Qt/DPI and full suite not run. No new dependencies or models.
