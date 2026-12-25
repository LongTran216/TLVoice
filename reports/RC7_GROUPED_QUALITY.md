# RC7 rc24 — Grouped Fusion & Reference Quality
Base: rc23. No new dependencies.

Implemented: bounded exact normalized text comparisons across up to four contiguous ASR/OCR cues, retaining both original timelines. Competing group matches rejected; direct pair review retained. Clone workspace optional signal audit runs in TaskWorker, does not modify or reject source. SRT benchmark compares normalized concatenated text with exact edit distance; does not measure timing or speaker accuracy. No automatic correction, no new model integration.

Verification: 42 targeted pytest tests passed in 0.44s on Linux (test_rc24_quality, test_rc23_fusion_review, test_rc7_integrated_acceptance, test_rc7_next_acceptance, test_adaptive_asr_141, test_precision_154, test_precision_161, test_tts_voice_1251, test_ocr_quality_guard_rc7). Bit-vector edit distance compared against reference implementation on 200 deterministic random string pairs. Synthetic audio diagnostics tested. No full regression, real model inference, Windows GUI or clean portable acceptance.

Use: `.venv\Scripts\python.exe -m vnvoice.subtitle_benchmark reference.srt old.srt new.srt` with human-verified reference for same media and language; CER is normalized text error including insertions/deletions, independent of segmentation. Not a timing metric. Clone workspace: select file then click Kiểm tra chất lượng mẫu giọng. SoundFile-supported formats only; warnings are signal heuristics, not speech/noise/speaker detection.

All remaining prior release gates retained in docs/BACKLOG.md. No Stable claim.
