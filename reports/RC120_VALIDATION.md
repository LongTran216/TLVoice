# RC120 Noise-aware ASR
- Source: RC119. Optional ASR-only bandpass (75–6500 Hz) or mild FFT denoise (6 dB, adaptive noise tracking). Default off. No new dependencies.
- Speech-First unions original/filtered VAD evidence; speaker diarization, independent review and final acoustic alignment use original PCM. This is not source separation and may increase false positives or suppress speech. No automatic selection of best transcription.
- Original source and shared PCM remain untouched. Filter output must have identical sample count; FFT delay compensation 400 samples at 16 kHz verified on local FFmpeg with impulse, not every Windows build. Cancellation and atomic publication.
- Manual and batch configuration; local ONNX primary ASR not supported by filter. Batch imported subtitles bypass ASR as before.
- 51 targeted tests passed, including 6 new tests; compileall src/tests succeeded. No Windows Qt, real Whisper inference, WER/CER benchmark or full regression. No actual noisy movie supplied. Timeline backlog unchanged.
- Suggested evaluation: compare off/bandpass/denoise on manually annotated noisy clips; report CER, omissions, hallucinations and timestamp errors. Future: selective raw vs enhanced retry, optional source separation, stereo channel selection, OCR cross-validation.
