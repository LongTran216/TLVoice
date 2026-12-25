# RC533 – Balanced AV Evidence

## Implementation
- GUI AV review explicitly selects at most 30 complete 1.6 s windows from the existing unlocked, non-overlapping eligible cues. Round-robin existing labels, prioritizing rare labels if there are more labels than slots; breadth-first midpoint sampling within each label; chronological decoding order. Blank labels remain eligible. These are labels, not verified identities.
- Validate the complete, consistent set of competing tracklets and valid 112x112 crops before any ASD inference. Missing/invalid crops, changing face sets, or duplicate tracklets cause a conservative skip; no budget charged for such skips. Existing maximum 24 ASD calls and 1200 frame limit remain unchanged.
- GUI report includes sampling counts, actual ASD calls, incomplete-competitor skips, budget deferrals and per-label selected/scored counts. Scored indicates a report with experimental scores, not a verified identity.
- No new model, automatic role/TTS change, or persistent biometric data. No face re-identification or cross-scene identity claim. Actual ASD processing is still chronological and the inference budget may be exhausted before every selected label is scored. Short/overlapping/locked cues remain excluded from this visual review. No model or Windows GUI validation, no speed or accuracy claim.

## Tests
8 new tests; 35 targeted passed; 1102 passed, 2 skipped in expanded RC4xx/RC5xx regression (14.96 s). Synthetic data/SDK tests only; see RC533_TESTS.txt.
