# RC554 — Acoustic-adaptive recovery

Changes in the existing selective main ASR path with adaptive_gaps enabled:
- Bounded triage of up to 512 gap jobs, three 40 ms samples per job. Sustained out-of-band dominance is a lower scheduling priority, not a speech rejection criterion. Quiet in-band speech remains eligible. Longer queues retain the old ordering.
- Weak nonempty first-pass candidates may receive the same contextual retry previously reserved for empty candidates. Confirmation and absolute timestamp protection remain mandatory; no extra budget ceiling is introduced.
- Weak unconfirmed regions can be passed as empty evidence to the existing optional independent verifier. Existing verifier budgets still apply.
- Report records acoustic triage and weak contextual retries. No new model or dependencies. Other modes unchanged.

Tests: 19 focused tests passed; RC4xx 889 passed; RC5xx plus test_rc149_pipeline_recovery and test_rc121_coverage 352 passed, 2 skipped. Counts overlap focused tests, so do not add them. The regression groups overlap neither each other nor RC4xx. Synthetic audio and mock ASR only; no real Whisper accuracy, Windows GUI or full application suite measurement. Spectral priority is not a music/speech classifier; may delay genuine speech. Additional retry can consume budget otherwise available to other gaps. No measured end-to-end speed improvement.
