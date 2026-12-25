# RC243 – Recognition & Speaker Accuracy
Base: RC242 Recognition Quality Simplification. Version 18.0.6rc243.

## Implemented
- GUI Q8 v1/v2 selector persists selection and passes a concrete variant to the queued classifier and neural speaker profile. Existing model installer uses VNVOICE_VOICE_CLASSIFIER_VARIANT; no model bundled or downloaded automatically. v1 remains default unless configured otherwise.
- Selected/unknown-only binary retry preserves whole-video Sherpa evidence but only calls ONNX for selected unlocked cues; no propagation from unrelated cues. Source, label, and lock guards retained.
- Experimental speaker split: enabled only with VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT=1 and automatic speaker count. At most 32 embedding calls; only complete groups of 4–8 independent turns of 1.8–6 seconds; unique two-way partition with at least 2 turns per side, within-cluster cosine >= .88 and between-cluster cosine <= .45. No split for overlapping, missing, invalid or ambiguous evidence. These are uncalibrated heuristic thresholds. Existing embedding cache reused; result cache distinguishes experiment state. No text/timecode changes.
- Portable executable naming updated. No dependencies added.

## Verification
- 124 passed, 1 skipped in broad speaker/classifier/quality tests (see rc243_speaker_tests.txt).
- 69 passed in focused final tests including portable, overlapping with broad tests; 6 new tests.
- Python compileall passed. Real FFmpeg decode with simulated classifier tested. Full suite not run to completion in this turn (streaming execution unavailable).
- PySide6, ONNX Runtime, Sherpa and Faster-Whisper absent in this environment. No real model accuracy, Windows GUI/DPI, or Portable inference benchmark. No demonstrated DER or gender-error reduction. Split feature experimental and disabled by default. ASR retry/quality choices inherited from RC242; no new ASR algorithm. No new restoration features. GUI selection applies to video speaker analysis, not all external API/batch callers.

## Usage
Install v2 if desired in PowerShell: `$env:VNVOICE_VOICE_CLASSIFIER_VARIANT='v2'`, then ` .\INSTALL_VOICE_CLASSIFIER.bat`. Select Q8 v2 in video speaker settings; select v1 to return to previous model. For experimental split, set `$env:VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT='1'` before RUN.bat, and use automatic speaker count; remove variable to disable. Do not interpret similarity thresholds as calibrated accuracy. Review results before TTS.
