# RC675 – Persistent Exhaustive Speech Recovery

- Mixed automatic collection executes all scheduled recovery batches sequentially, within each batch's existing target limits (12 windows, 45 seconds).
- Snapshot-bound queue, cursor, accumulated proposals and partial-batch count persist atomically in mixed-review checkpoint. In-flight batch is not marked complete.
- Exact duplicate proposals are removed; stale callbacks cannot advance a different batch. Manual addition replacement is blocked while a scheduled queue exists.
- Reports attempted batches, not verified speech completeness. Empty output and reported remaining/deferred work are flagged; no automatic declaration of silence.
- Stops automatic continuation on checkpoint write failure when resume enabled. Resume uses identical source, settings, subtitle snapshot and regenerated schedule.
- Legacy/manual addition group without schedule is recollected when automatic mode is explicitly started.
- Existing inference budgets may still defer work inside a batch. No per-region successful inference ledger or automatic retry of deferred regions. No real model or Windows GUI validation.
- 31 targeted tests passed on Linux/Python 3.13; initial TTS tests failed because default data directory was not writable, rerun with isolated VNVOICE_DATA_DIR passed. No new dependencies/models.

