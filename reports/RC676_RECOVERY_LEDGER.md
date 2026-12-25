# RC676 – Adaptive Recovery Evidence Ledger

- Per-window geometry ledger reconstructed from persisted schedule and unapproved proposals; states pending batch, no proposal, partial proposal coverage, full proposal coverage. None means no verified speech claim.
- Union of proposal intervals avoids double counting; report lists remaining uncovered durations and up to 40 region timecodes in mixed review. Per-batch partial outcomes persisted; old checkpoint entries retain unknown flags.
- Does not infer successful per-region ASR from batch-level results. No automatic retry or model benchmark yet. Existing RC675 scheduling remains unchanged.
- 30 selected pytest tests passed (including 2 new tests); Python runtime 3.13.5. Windows GUI and real ASR not tested. No new dependencies or models.
