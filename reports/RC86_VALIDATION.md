# RC86 validation

Implemented: Sherpa continuity guard on cross-cue recovery candidates after independent ASR consensus; rejects ambiguous, overlapping, multi-speaker or unsupported windows (support >= 0.70 required). Does not affect initial exact-text reconstruction. Optional existing Chinese LocalCTC model contract for accepted recovery candidates; keep original ASR coverage and constrain timing to OCR window, otherwise retain original/provisional timing. No automatic application. No new model download or dependency.

77 selected pytest tests passed (RC86, RC85, RC84, RC83, RC82, CTC, RC81, RC80). Python compileall passed. New model checks use synthetic turns and mocked aligner with actual WAV I/O. No real model inference, full video accuracy benchmark, Windows GUI or portable executable validation. Sherpa may increase processing time for cross-cue proposals; absent or failing Sherpa suppresses those proposals, not all recovery. Missing CTC leaves original/provisional timing.

Outstanding: full speaker-aware initial Hybrid fusion, gender classifier accuracy, audio audition in review, multiple/time-dependent OCR regions, reusable cross-video presets, Batch/API parity, per-cue TTS retry, GUI/DPI and portable build acceptance. All previous limitations not explicitly addressed remain.
