# RC82 — Hybrid Subtitle Reconstruction

Base RC81. No new mandatory package or model; existing Tesseract chi_sim is required for Hybrid. Python 3.11 CPU-only remains target.

## Implemented
- Whisper precise/CTC pipeline opts into conservative within-segment repair of fragments shorter than 700 ms or one alphanumeric character. No merge over sentence punctuation, gaps >650 ms, or groups >6 seconds. Legacy helper default unchanged. Short legitimate interjections or long pauses are preserved; no cross-segment ASR-only merge. Cannot infer speaker identities at this stage.
- Recognition panel: ASR + OCR button restores access to existing Tesseract frame/ROI/cache infrastructure (balanced 4 fps; Chinese simplified). User enters ROI fractions, selects JSON audit. Uses current ASR options and optional cache, no network downloads. Existing ASR-only and soft subtitle flows retained.
- Hybrid reconstruction only combines 2–8 adjacent cues when complete normalized text agrees with stable OCR, confidence >=.85, >=2 observations, unique overlap, >=75% overlap coverage, gap <=350 ms, total <=6 s; no merge of labeled/karaoke/different-position cues or across terminal punctuation. Original outer ASR timecodes retained; no invented content. Unknown speaker changes can still occur, so review and run RC73 speaker alignment afterwards.
- Explicit manual 1:1 text suggestions require unique stable visual evidence, >=75% temporal overlap and >=.50 normalized text similarity. Nothing selected by default; selected proposals change only text. No OCR-only speech inserted. Reports contain source ASR cues before fusion (not raw model tokens), original OCR, all overlap comparisons, unmatched ASR, merges, manual candidates and final selections. Existing primary checkpoint retains raw ASR segments when enabled. Source/table changes invalidate application. Reports are local. OCR confidence is not calibrated accuracy. No independent audio player in review dialog.
- Existing legacy hybrid API behavior unchanged when new fusion_preference is not selected; new UI uses reconstruct policy. Existing recognition checkpoints have release-specific identity, so old checkpoints may not be reused. Portable naming updated, not built.

## Real sample check
Read submitted ASS via application parser, 770 cues. Strict integer-ms count: 432 cues shorter than 1000 ms (prior floating-point analysis reported 433; integer count is authoritative). Actual 45.260–48.910s excerpt added as regression: missing content is not invented by concatenation; visual disagreement is flagged. Visual text in this regression is a manually transcribed example, not fresh OCR inference. No video or full user subtitle bundled.

## Acceptance
89 selected tests passed (see RC82_TEST_RESULTS.txt), compileall passed. Test new fragment guard, exact/ambiguous OCR matching, protected cues, cancellation, explicit manual correction, sample missing text, mocked integration, prior OCR/ASR/cache/scheduler regressions. No real AI inference, no Windows/PySide6 GUI run, no new CER/WER/DER or runtime/RAM benchmark. No claim of corrected full video.

## Outstanding
Automatic missing-word recovery from OCR plus acoustic evidence, new forced alignment, integrated speaker boundaries in Hybrid, automatic ROI preview, OCR-only GUI extraction, full character matching, selective TTS regeneration, universal scheduler, Batch/API parity, GUI DPI, portable Windows acceptance. RC76 exit cause not verified. No reduction of quality thresholds or model additions. See RC81 and earlier validation reports for remaining scope.
