# RC556 — Adaptive Partial Coverage Recovery

- Source: RC555. Only adaptive gap recovery changes. Confirmed additions no longer imply complete hole coverage. Residual VAD intervals >= 800 ms are queued after original jobs, capped at 64 followups, one generation only. Existing global/local budgets apply; residual after a followup is reported as partial_coverage and offered to the optional independent verifier. Short tails are not automatically retried. Budget-denied residuals remain unresolved.
- Context padding per side: 600 ms for gaps <=2s, 400 ms for <=6s, 250 ms otherwise. Exact PCM and stage checkpoint checks remain in place. Progress is monotonic despite appended jobs.
- Synthetic regression: two original holes (1s, 3s); four calls recover only two 1s cues in RC555. RC556 makes two more calls and recovers the remaining 2s, without overlapping confirmed rows. This is simulated ASR, not a measured word error rate or wall-clock speedup.
- Focused 23 tests passed. Expanded suite 1248 passed, 2 skipped (see RC556_TESTS.txt). Compileall passed.
- Limitations: residual VAD is not proof of missing speech, so extra calls can be unnecessary. No additional budget allocated specifically for followups; no recursive retries. Real Whisper, Windows GUI and CPU performance benchmarks not run. Shared cross-task evidence and CPU-adaptive time prediction still pending.
