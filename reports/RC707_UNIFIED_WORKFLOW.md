# RC707 – Unified Autonomous Workflow

Scope: final integrity gate integrated into the existing production director, not a new ASR engine.
- All graph stages must be verified before completion.
- Every verified output is checked again against its recorded stat signature; changed or missing output invalidates its dependent checkpoints, retaining independent checkpoints.
- Cancellation and source checks run before and after final verification.
- Manifest records verified stages and subtitle warning count; subtitle structural errors block downstream processing. Warnings remain non-blocking.
- No new dependencies or models. No automatic rewriting of subtitles.

Validation: 50 passed in targeted RC701–707, autonomous, production and hardening regression tests (5 new RC707 tests included). Full Windows GUI, real AI model benchmark and semantic completeness not verified. Signatures use path, size and mtime, not content hash; concurrent changes after verification remain possible.
