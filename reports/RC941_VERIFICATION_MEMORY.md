# RC941 – Intelligent Verification Memory

- Reuse verified decoder rows, not a previous conflict verdict. Re-project and classify against current hypotheses.
- Existing source/model-scoped checkpoint; key also includes exact float PCM digest, context, language, CTranslate2 runtime and decoder contract epoch.
- Replay does not consume ASR budget; max 8 cache hits and one fresh decode per invocation. Nonempty validated rows only; errors and empty results not persisted. Existing checksum and cache pruning integrated.
- Same model evidence is correlated; no automatic subtitle replacement or independent consensus claim.
- Tests: 8 focused RC940–941; 430 selected regression tests RC870–941 plus RC99. Synthetic ASR, no Windows or real-model benchmark.
- Caller must use existing model/source-bound checkpoint scope; arbitrary checkpoint directories are not supported. Cache misses can require additional bounded PCM reads.
