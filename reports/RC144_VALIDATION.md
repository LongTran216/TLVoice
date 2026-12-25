# RC144 – Deep Hybrid Recognition
Base: RC143, 18.0.6rc144. No new dependencies. Windows CPU-only target unchanged.

## Implemented
- Hybrid chooses OCR strategy according to recognition mode: fast 2 FPS (no native boundary refinement or extra OCR-guided acoustic recovery), balanced 4 FPS, adaptive 8 FPS, precise/Speech-First 12 FPS. Manual/other modes use adaptive OCR. Existing ASR configuration is preserved.
- Adaptive profile scans an 8 FPS grid; reuses only byte-identical OCR inputs (existing bounded cache), disables approximate near-duplicate shortcut. Native source-PTS refinement uses a deterministic plan of up to 12 unique boundaries per 60-second bucket, prioritizing review flags, short durations and low confidence. Unselected boundaries remain unchanged and counted as deferred. Checkpoint identity includes the boundary plan; prior refinement checkpoints are invalidated safely. Balanced and precise use existing full boundary refinement. Sampling is not fully variable-rate and can still miss short subtitles; moving background may increase calls.
- Hybrid report classifies exact agreement, weak visual evidence, ambiguity, text conflict, numeric conflict, visual-only and speech-only. No automatic corrections from these labels; preserve ASR timing and original evidence. Legacy hybrid matching rejects numeric conflicts. Existing exact reconstruction, explicit manual review, two-engine recovery and CTC safeguards retained.
- OCR-guided recovery keeps 16-region / 45-second input-window budget, prioritizes isolated omissions then OCR confidence; reports eligible/planned/deferred regions. Budget is input duration, not execution time, and applies separately from ASR/CTC stages. Existing recovery model requirements retained. UI review summarizes evidence and deferred boundaries and recovery plan.

## Verification
196 selected tests passed (30 test modules), including nine new RC144 tests. Actual FFmpeg synthetic clip; OCR reader injected, ASR/CTC mocked or synthetic signals. Source/test syntax parsed; ZIP integrity checked after packaging. See RC144_TEST_RESULTS.txt.

## Limitations / carry-forward
- No real Whisper, Tesseract, SenseVoice, Paraformer or CTC inference benchmark in this environment; no Windows 11 Qt acceptance, complete test suite or portable executable build. No demonstrated CER/WER, RTF, peak RAM or speed gain. 8 FPS can cost more than RC143's 4 FPS on changing backgrounds. Budgeted refinement may leave uncertain boundaries unresolved.
- Not a unified global verification queue, not a new fully adaptive sampling engine or a hard-subtitle classifier. Existing region proposal plus manual confirmation remains. ASR still processes full audio and OCR does not route the first ASR pass. No calibrated acoustic speech/music classifier, separation model, independent overlap tracks, general multilingual alignment or full UI redesign. Carry these into later scope; RC145 should measure real workloads before tuning defaults.
