# RC30 Precision ASR Workspace

- Removes video OCR/Hybrid workspace and dedicated GUI handlers; document OCR and subtitle-removal OCR retained.
- Whisper precise defaults; shorter word-gap and duration splitting. ONNX sentence-aware acoustic splitting, stricter content guard.
- Long cue and unexpected-script warnings.
- Prior targeted run: 52 passed in 1.76s. Packaging recheck: 5 RC30 tests passed; compileall succeeded.
- Full regression, native Windows GUI and real-model inference not verified.
