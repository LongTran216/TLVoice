# RC89 – validation

Base: RC88. Compact font selector (360 logical px), palette (220), font/size row (500); popup capped at 420 × 340 logical px and clamped to available screen geometry. Original QFontComboBox model, editing and currentFontChanged retained. Static assertions only; no Qt runtime available, so popup behavior under Windows style, resize and DPI remains unverified.

Stock voice classifier/VAD shares up to 4096 results in RAM across tasks using exact PCM SHA-256, pinned classifier hash and installed runtime versions. Custom injected engines do not share results. Existing classifier initialization and FFmpeg decode still run; no persistent cache or unified decoding. No change to inference thresholds or model weights. Test uses real FFmpeg with mocked classifier/VAD and identity. Full suite and real AI inference not run. No measured accuracy or speed gain.

66 selected tests passed, compileall passed. Portable filenames updated, not built. Remaining RC88 backlog retained; preview indexing, unified decoding, automatic character matching, selective TTS retry, multi-region OCR and Batch/API acceptance not completed.
