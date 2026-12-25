# RC729 – Deep Speaker Intelligence
Base: RC728. Scope: existing manual-approval acoustic fusion, not automatic diarization or gender classifier.
- Cache failed embedding extraction by exact PCM fingerprint for this invocation only; no persistent negative cache. Four identical valid-quality anchors with failing extraction now consume one model call instead of four. No identity assigned.
- Incompatible embedding dimensions across coherent reference banks are a cross-profile conflict, not a complete reference bank. No target inference in this case. UI wording covers incompatible and similar profiles.
- Cancellation checked even when the last model call fails or returns invalid data. Replacement samples rechecked for overlap before PCM reads.
- Existing manual approval, thresholds, locked rows, model and dependencies unchanged. Conservative abstention is intentional. No retry for identical failed input within the invocation (transient errors may require a new invocation).
- 7 new tests, 168 selected regression tests passed. Initial test fixture used constant PCM rejected by existing signal gate; corrected to use the existing modulated fixture. Linux Python; no Windows Qt visual, real Sherpa model, or video DER benchmark. Not full-suite or portable-runtime certification.
