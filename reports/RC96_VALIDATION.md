# RC96 – Unified Dialogue Architecture (foundation)

Base: VNVoice_18_Semantic_Acoustic_RC95_Source.zip
SHA-256: b482d7bda207d8053e6840a98b6263a79585594158e14aa7a2dd54ccb2586f58
Version: 18.0.6rc96

## Implemented
- Stable UUID metadata on editor table items, preserved by item cloning, sorting and session autosave/recovery. New/imported/re-recognized cues obtain new IDs. Split children receive new IDs. Existing schema-1 sessions can be loaded without IDs; malformed/duplicate IDs are repaired. SRT/ASS formats unchanged.
- Immutable DialogueRecord projections, cached until Qt model changes, shared by timeline and Cue adapters. CaptionIndex uses binary search over precomputed interval transitions and retains first-row priority for overlaps; interactive drag keeps the previous direct search. Bulk subtitle import rebuilds voice bindings once.
- IDs added to existing asynchronous table-state checks and translation result guard. Existing valid source-language link is preserved for explicitly edited translated text with unchanged time windows and known IDs. New source/ASR/import clears old link. Existing content-based casting locks remain unchanged.
- Dubbing fingerprint detects changes to dialogue, speaker assignments, voice mapping and selected synthesis settings, rejects mismatched worker results and warns before exporting a generated narration track in the current session. No deletion of audio or cache. Fingerprint is not a comprehensive model/voice-reference/emotion-data checksum and is not persisted across restart. Existing callback can still reject a result after visual-position edits because the older full-cue snapshot guard remains in force.
- No mandatory dependencies or new custom Qt layout. Existing ASR, OCR, translation, emotion and TTS pathways remain.

## Verification
- Full suite: 1526 passed, 6 skipped, 1 failed in 63.36s. The failure was a version-consistency assertion: pyproject was updated during the run after the package version had already been imported. It is not a hardcoded RC95 assertion. No test expectation was weakened.
- After metadata update: selected regression 36 passed in 1.07s, including the version consistency assertion. Full suite was not rerun after metadata update. Earlier selected run: 42 passed in 1.38s.
- Nine new tests cover UUID normalization, immutable projection, independent Cue adapters, lookup equivalence including overlapping intervals, source link preservation and dubbing fingerprint. Integration contracts are static; no live Qt runtime test was possible.
- Python 3.11 grammar parsed 452 Python files. Linux environment lacks PySide6, Faster-Whisper, Sherpa-ONNX, ONNX Runtime. No real GUI/inference acceptance or measured accuracy/speed improvement. Portable scripts versioned but no Windows portable build tested.

## Remaining scope
The Qt table remains authoritative. Full canonical dialogue storage with independent source/translation/audio/evidence/lock records, stable IDs in persistent AI checkpoints and Batch/API, selective TTS regeneration, migration of casting locks, persistent output provenance, and Timeline-first GUI redesign are not implemented. Existing checkpoint and TTS cache policies remain. Keep RC97 workspace redesign and RC98 benchmark/portable acceptance on roadmap.
