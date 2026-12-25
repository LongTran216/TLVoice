# RC126 – Deep Audio Intelligence (stereo recall and regional checkpoints)

- Automatically inspect first audio stream for native stereo; extract two channels with the same PCM timebase, require matching sample count. Fall back to existing mono processing if unavailable or incompatible.
- Only decode stereo channels for unresolved gaps after mono acoustic views; preserve original cues; lone hypotheses remain available for independent confirmation.
- Per-window/per-view Whisper checkpoint with PCM digests (original, filtered, bandpass, stereo), model metadata, version and recognition options. Existing cache pruning includes recall files. Independent engine/CTC results are not cached per region.
- Tests: 39 passed, including 5 new tests, actual FFmpeg stereo extraction and simulated ASR. No new dependencies.
- Not validated: Windows GUI, real AI inference, CER/WER, full regression, actual film coverage. AI source separation, overlapping-window decoding, within-cue completeness and OCR fusion remain outstanding. Stereo agreement is not independent model evidence. Stereo alignment is checked by sample count, not independently measured acoustic synchronization. Extra disk space and CPU required; active cache budget is soft.
