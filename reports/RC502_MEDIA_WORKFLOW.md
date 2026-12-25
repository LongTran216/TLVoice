# RC502 — Media Workflow Safety

Base: RC501. Translation resumes exclude completed rows from the estimated input/output token budget (existing explicit row caps remain); progress reports recovered rows before new requests. No translation model or prompt policy change. Existing checkpoint format retained.

Dubbing snapshots every selected voice's database reference path and file metadata before synthesis. Verifies the binding before processing each cue, after native TTS and before publishing output; also covers unique cues without checkpoints. Cancellation after native TTS avoids starting the filter. This is metadata/path protection, not a cryptographic content check, model identity validation or atomic database transaction. Native TTS is not interrupted immediately. Existing cache namespace retained. No new dependencies or models. Extra database lookups may add overhead; no measured production speed improvement claimed.

Tests: 3 new; focused 33 passed; expanded 980 passed. The expanded selection differs from RC501 and includes translation and dubbing regression tests. Not full-suite, Windows GUI, or actual model acceptance. Remaining RC500/501 scope: recognition overlap, model performance/accuracy benchmarking, full workflow and UI acceptance, translation quality and TTS audio quality optimization.
