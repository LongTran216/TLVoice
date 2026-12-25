# RC705 – Self-Verification Intelligence

Base: RC704. Extend existing StageDirector without adding a parallel orchestrator.

- Check signatures of direct and transitive dependencies before stage work, after action and validation, and before accepting reused output. A changed dependency invalidates its downstream checkpoints; independent branches survive. Stop safely; resume production to rebuild affected branches.
- Reject missing output or an unchanged stale output after an action. Existing checkpoint reuse remains valid only after validation.
- Optional bounded retry (one additional attempt) on ValueError in output validation only; enabled for subtitle preparation. No automatic retry on action exceptions, interruption, dependency changes, expensive model stages or remote API calls.
- Record attempts, retry count and validation error messages in production telemetry.
- No dependency or model additions. Signatures are metadata-based, not cryptographic hashes.

Verification: 56 passed in selected production and RC701–705 regression tests, including 8 new RC705 cases. FFmpeg integration uses synthetic media. Full suite, Windows GUI/DPI and actual AI model benchmarks not performed. No claim of measured ASR/TTS speed or accuracy. Source archive only; no offline runtime payload.
