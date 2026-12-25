# RC152 validation

Base: supplied RC151 ZIP. Version 18.0.6rc152. No new dependencies or model files.

- Unified source selector and launch action, soft subtitle path hides ASR controls; advanced precision preset moved into advanced panel. Updated two historic static UI tests solely for intentional replacement of old launch buttons.
- Central GUI option normalization: Fast disables recall/independent verification/consensus and uses fast alignment; ONNX ignores Whisper-only options. Explicit non-fast choices and selected model preserved. Hybrid policy preserves RC151 profile and recovery decisions.
- Worker diagnostics for ASR, Hybrid and ROI: unique atomic JSON, actual elapsed wall time, progress label observations, error/cancellation status, source basename and existing engine telemetry where available. Bounded observations (512 per worker); no transcript storage. Diagnostic I/O failures do not discard recognition output. Does not measure queue delay, GUI review or output publication; labels are not precise stage timings.
- Existing source/table revision guards and Hybrid review/report workflow retained. No change to core inference algorithms or model dependencies. Separate ROI and report dialogs remain.

Validation: Linux Python, selected recognition/OCR/ASR/timing/region regression suites, including RC140–RC152 and workspace assertions. 330 passed, 2 skipped. Python compileall src and scripts succeeded. See RC152_TEST_RESULTS.txt. No full suite run. PySide6 unavailable in the validation environment, so no live GUI acceptance. No actual model weights/inference benchmark or Windows acceptance. Speed gains cannot be quantified. Remaining RC151 limitations persist (coarse grid may miss very short captions, moving backgrounds may trigger repeated OCR, budget excludes primary inference, no hard mid-inference interruption). RC153 should perform real model acceptance before changing default algorithmic choices.
