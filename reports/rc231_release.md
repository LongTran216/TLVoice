# RC231 – Adaptive Resource Intelligence
Base RC230; source 18.0.6rc231.

- Retain a single regional Whisper model across successful cue-review tasks, sharing with single-region recognition, only if available memory is at least 5 GiB, not Eco, and within the existing 90-second idle expiry. Other foreground model tasks evict the region lease. Word-region fallback still releases immediately. Failed or cancelled cue review releases its acquired model. This is process-local, not a global model pool.
- Recheck model metadata signatures after loading; reject observed changes during load. Metadata is not a cryptographic integrity guarantee. Keep CPU int8, model settings, checkpoint policies and inference parameters unchanged.
- Add cumulative load/hit/release counts and completed load duration to resource status; GUI audit records process-local deltas, not exclusive attribution under concurrent activity.
- Correct stale RC223 executable naming in portable builder and verifier to RC231; no portable binary built.
- No new dependencies. 103 selected regression tests passed on Linux Python 3.13.5, see rc231_selected_tests.txt. New tests use fake models; actual Whisper/VieNeu inference, performance, Windows/Python 3.11, DPI, full suite and portable acceptance remain unverified.
- Remaining: system-wide adaptive admission, cross-task reuse outside regional recognition, manual library I/O off GUI thread, cache consolidation, workflow ETA, real AI benchmarks and offline acceptance. See RC230 release gates.
