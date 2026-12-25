# RC803 – Adaptive Production Director

Base: RC802. Version 18.0.6rc803.

- Publish a SHA-256-verified MP4 checkpoint via hard link before output inspection, not only after cooperative cancellation.
- Mux checkpoint logical cache budget: 4 GiB. Video/audio cache budgets unchanged. Copy-based fallback after cancellation still limited to 512 MiB.
- The checkpoint and staged MP4 share data blocks on supporting file systems. Restore still copies and hashes the staged file. No claim of end-to-end speedup.
- Test subprocess exits using os._exit(77) at verification progress; next invocation restores the mux; checkpoint removed after successful publication. Hard link failure test confirms source preservation and temporary-file cleanup.
- Latest focused regression: 14 passed in 9.48 seconds (RC800–803); previous identical group 14 passed in 9.56 seconds, recorded in rc803_regression.log.
- Limitations: no recovery during incomplete mux or before checkpoint publication; no power-loss durability guarantee; abandoned work directory after abrupt exit is not automatically cleaned; no native Windows/NTFS or long-duration benchmark; full application regression not run. On unsupported hard links, proactive checkpoint is skipped. No new dependencies or models.
