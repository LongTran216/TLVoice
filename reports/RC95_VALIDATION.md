# RC95 – Semantic & Acoustic Intelligence

Base: VNVoice_18_Speech_First_RC94_Source.zip
SHA-256: b05294e2a482f4ac1e52b4d3b23d17ae4e030ed380f425bbf4edeea4e62149a0
Version: 18.0.6rc95.

## Implemented
- Speech-First only: reconstruct segments when word timestamps and text are complete. Split at explicit end punctuation or independently supported speaker changes. Merge fragments of 1–2 alphanumeric characters when the same Sherpa turn covers both, gap <=350 ms, combined duration <=6s, and no explicit sentence boundary. Protect a set of common Mandarin interjections. Speaker evidence needs >=80% coverage by a single turn, no conflicting labels, and >=0.70 support when a score is provided. No missing text is invented. This is rule-based, not a semantic language model.
- Existing CTC/energy alignment retained. Guard changed timing against loss of known speaker evidence and revert to original boundaries if reversion causes overlaps. Record reconstruction and alignment counts in existing Speech-First coverage report and quality center. No change to raw checkpoint format.
- Add menu Kiểm tra / Căn chỉnh → Nhận dạng lại câu được chọn (nguyên ngữ). One unassigned, unlocked original-language cue, explicit language and installed Whisper, 200–25000ms. Decode/cache source PCM, infer only selected sample range; confirm before text-only change, check source/table/locks again, preserve timecode, record undo and autosave through existing mechanism. Cancel/progress connected to worker; no claim of interrupting a native inference call. Existing outputs must be retranslated/rerendered after changes. No new dependencies or layout redesign.
- Keep existing recognition modes, RC93 translation/Web Bridge, RC94 checkpoint/recovery, OCR and CTC routes; portable names updated.

## Verification
- Full pytest before final GUI worker wiring: 1517 passed, 6 skipped, 66.42s. After worker wiring, selected regression: 26 passed, including static wiring test. Full run not repeated after that final change.
- Python 3.11 syntax parse: 450 Python files. ZIP integrity checked separately.
- Linux environment lacks PySide6, Faster-Whisper, Sherpa-ONNX and ONNX Runtime. AI tests are mocked. No GUI, real model inference, CER/WER/DER/timecode/RAM/RTF acceptance, or portable build on Windows. No claim of measured accuracy increase.

## Remaining scope
- No new semantic LM, new forced-alignment model, guaranteed recovery of omitted dialogue, speaker-aware guard for all OCR reconstruction paths, or new ASR engine consensus. Existing CTC/consensus/Hybrid paths remain optional. Fragment merging requires Sherpa evidence; punctuation-only mode may retain fragments. Selected re-recognition uses current timecode and no extra context, cannot recover speech outside it; does not edit assigned roles or linked translations. Does not automatically invalidate previously rendered files.
- Unified Dialogue Model, stable IDs across edits, integrated timeline inspector, multi-region OCR, selective TTS regeneration, Batch/API parity and Windows/Portable acceptance remain open for RC96–98.
