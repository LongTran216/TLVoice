# RC763 – Intelligent Speaker Profile

Base: RC762. Changed speaker_identity_verify.py: rival search and ranking use the gap between actual validated speech intervals; 30 s horizon unchanged. A preceding 39 s rival turn ending 5 s before the target is now included even when its start is 44 s away. Same-vector rival vetoes inheritance; distinct rival allows verification; exhausted budget abstains. No new models or dependencies. Existing inference budget and similarity thresholds unchanged. Additional eligible rivals can consume more of the existing budget and leave more targets unresolved. Synthetic PCM and mock embeddings only; no real model or Windows GUI validation. No full-suite regression.

Regression: 318 passed, 1 skipped in 13.93s. Three new parameterized cases.
