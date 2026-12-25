# RC552 – Context-first missing dialogue recovery

- Dialogue balanced mode: primary packed decode then selective real contiguous context on residual intervals, rather than a second synthetic packed pass before context. No change to fast, deep, music or point recognition. Existing budgets, source guards and no-overlap mapping retained.
- Reuse task-local SHA256 PCM fingerprint for independent verifier checkpoint, without sharing engine-specific cache keys.
- Show source PCM preparation and worker elapsed times in review. Newly added residual/independent proposals require individual selection, not bulk low-risk selection.
- No new dependencies or models. Tests use simulated ASR and real PCM fixtures; no real Whisper accuracy, Windows UI, CPU/RAM benchmark. The changed balanced route may miss an utterance that only the previous alternate pack recovered; deep mode retains that path.
