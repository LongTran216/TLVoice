# RC702 – Persistent Recovery Intelligence
Base: RC701 supplied in this conversation. Scope: automatic dialogue recovery and pipeline resume.
- Atomic, checksummed, bounded snapshot ledger for completed empty batches only. Key uses existing pipeline source/model/cue/VAD/settings/lock scope. Incomplete, deferred, nonempty or stale worker results do not qualify. No evidence of silence or lexical correctness is inferred.
- Exclude saved intervals from future automatic scheduling with resume enabled. Keep 2 batches / 45s each; explicit reset or resume off allows retries. Exact snapshot changes invalidate ledger reuse; no migration of negative evidence across edited subtitles.
- Explicit pipeline restart no longer treats a completed recovery stage as sufficient when current gaps remain without complete empty-batch coverage. Restarts stage planning; can repeat timing/content work. Dashboard reports saved attempted duration and recommends listening when all gaps have been attempted.
- No new models/dependencies. Existing manual review remains required. No automatic export.
- Synthetic 100s case: two completed empty batches cover 90s; next session schedules remaining 10s, not the first 90s. Incomplete empty batches are deliberately eligible for retry.
- Tests: 14 passed targeted; 131 passed / 3 skipped RC670–702 group (overlap; do not sum). Python compileall passed. No real ASR benchmark, full suite or Windows GUI/DPI verification. Source ZIP only, not self-contained portable runtime.
- Limitations: conservative exact snapshot invalidation; completed nonempty proposals are not persisted by this ledger; ledger assumes single application writer (atomic files but no concurrent merge lock); model identity uses existing metadata scope. No claim of measured WER or RTF improvement.
