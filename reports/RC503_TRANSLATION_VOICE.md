# RC503 — Contextual Translation & Voice Checkpoint

## Changes
- Contextual Gemini translation now includes up to eight completed rows adjacent to unresolved IDs inside the requested range. They are context only, not new translation targets; trimmed under the existing input estimate budget. Existing checkpoint digest retained.
- Dubbing uses existing narration HF inventory helper (package versions, refs, snapshot metadata, engine source and environment), with a separate checkpoint namespace when inventory can be identified. Selected reference samples are hashed once per distinct path in that mode. Inventory rechecked before publishing newly synthesized base/alternative checkpoints and before final output/review. Existing old checkpoint files are not deleted.
- Unknown inventory deliberately retains the old key for compatibility; no guarantee of correct model provenance in that mode. Inventory metadata is not proof of weights actually loaded by the SDK; a loaded model may remain resident across changes. Reference hash is not rehashed on every cue. Model inventory scans may add overhead; no real-model performance benchmark available. No new dependency/model.
- Tests cover sparse context, partial response retries, model namespace changes, and change during synthesis preventing cache publication and preserving output.

## Acceptance
20 focused tests passed. Expanded regression 994 passed. Full suite, native model inference, actual translation quality, Windows GUI and CPU/RAM benchmarks not performed. This is an experimental source release, not production certification. Next: fail-closed unknown model provenance with explicit migration policy; measure inventory scan cost; verify model actually loaded; benchmark contextual translation and TTS with real data.
