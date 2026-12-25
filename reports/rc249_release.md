# RC249 – Speaker Boundary Intelligence

Base: RC248 Contextual Speaker Verification. Scope: selected-cue speaker boundary review and bounded regional verification.

- Explicit selected-cue review may include previously assigned labels; default all-cue review still protects assigned labels. Locked and karaoke cues always remain protected. Split proposals preserve original text and positions, and clear old speaker labels for reassignment after user approval.
- GUI sparse regional verification no longer automatically falls back to full-source ASR if the regional pass cannot prove a split. Deferred cases are counted and reported. Dense scopes or automatic language may still use full-source ASR; legacy API defaults remain compatible.
- Existing strict word timing, text matching, speaker overlap, neighboring cue and source/session integrity guards retained.
- Version and portable executable identifiers updated.

Verification: 97 passed, 1 skipped (selected speaker/alignment suite); compileall passed. Full suite timed out at approximately 25%; no final result and no full-regression claim. No real ONNX/Sherpa inference or Windows GUI/portable acceptance. Independent embedding verification, source separation, real accuracy benchmark and automatic cluster repair remain outside this patch. No new dependencies.
