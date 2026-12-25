# RC241 – Speaker Intelligence Pro: binary evidence and Q8 comparison

Base: VNVoice_18_RC241_Speaker_Intelligence_Pro_Source.zip. Same version 18.0.6rc241; this is a completion update, not a new roadmap version.

## Changes
- `speaker_identity.reconcile_binary`: binary acoustic casting uses independent cue evidence, not identity consensus. A strong model vote (score >= .85; >= 800 ms actual speech evidence inside the cue) can survive an inconsistent or missing diarization cluster. Known competing speakers, overlap, contradictory windows, multiple speech regions, unsupported timing, insufficient speech and non-finite scores are rejected. Leading/trailing silence alone is not a veto. No label propagation to weak cues. A model score is not a calibrated probability. Absence of an overlap annotation is not proof that overlap is absent. `reconcile_groups` remains unchanged for combined identity casting.
- GUI and autonomous pipeline use the same mode-specific decision policy. Manual row locks and source/cue revision guards remain in place. Mixed strong labels in a cluster are reported in GUI tooltips for review, not automatically treated as proof of distinct identities.
- `voice_classifier`: opt-in Q8 v2 (distinct filename, official SHA-256, validated download; v1 remains default), preserve any existing mismatched file rather than overwriting it; publish without replacing concurrently installed model. Region cache identity includes selected model hash. Autonomous non-speaker-only checkpoint identity includes policy and model hash, preventing reuse of results from the prior classification policy. Default-model preparation respects variant filename.
- `scripts/benchmark_voice_classifier.py`: compare two verified local ONNX files against user-reviewed CSV cue references. Reports wrong and unknown counts, total accuracy, coverage, accuracy among assigned labels, confusion table, load/processing times. This benchmark compares independent classifier and VAD outputs, not full Sherpa diarization or end-to-end GUI labels.
- No new dependencies. RC240 dialogue recovery retained.

## Q8 v2 trial on Windows 11

In PowerShell, inside the extracted VNVoice folder, with the standard environment installed:

```powershell
$env:VNVOICE_VOICE_CLASSIFIER_VARIANT = 'v2'
.\INSTALL_VOICE_CLASSIFIER.bat
.\RUN.bat
```

Use the same PowerShell session to launch; the variant environment variable is not a persisted GUI setting. If a custom `VNVOICE_VOICE_CLASSIFIER` override is set, it must point to the correct file for the chosen variant (or remove that override). Default source paths are `%LOCALAPPDATA%\VNVoice\voice_classifier\model_quantized.onnx` (v1) and `model_quantized_v2.onnx` (v2). Existing invalid files are preserved; rename/back them up manually before retrying. To return to v1, set `$env:VNVOICE_VOICE_CLASSIFIER_VARIANT = 'v1'` before starting. Model selection is experimental for v2; no automatic upgrade. Portable EXE runtime has not been tested with either variant in this environment.

Reference CSV format (fill in actual reviewed single-speaker, non-overlapping intervals; no inferred ground truth):

```csv
start_ms,end_ms,label
```

Allowed labels: `male`, `female`, referring to the intended acoustic dubbing categories, not personal identity.

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_voice_classifier.py --media 'D:\video.mp4' --reference 'D:\reviewed.csv' --v1 "$env:LOCALAPPDATA\VNVoice\voice_classifier\model_quantized.onnx" --v2 "$env:LOCALAPPDATA\VNVoice\voice_classifier\model_quantized_v2.onnx" --output reports\voice_comparison.json
```

Provide `--ffmpeg` with executable path if not on PATH. Output must be a new filename. A useful reference set includes both voice categories, short/long cues, quiet/noisy and difficult examples from the user's own media. Do not tune and report accuracy on the same reference set as if it were held-out evaluation.

Model references: https://huggingface.co/Alice-Sabrina-Ivy/voice-gender-classifier-onnx-q8 and https://huggingface.co/Alice-Sabrina-Ivy/voice-gender-classifier-onnx-q8-v2 . The v2 card documents the SHA-256 `fdc2dbdcf99b9217977f7472f7d677dd48219c4759ca3f38d0626b600d86c252` and label order male=0, female=1. Upstream reports improvement in their own quantization evaluation; no independent accuracy claim for VNVoice. Credit: JaesungHuh voice-gender-classifier, ECAPA-TDNN by Desplanques et al., quantized ONNX export by Alice-Sabrina-Ivy.

## Verification
- Linux Python 3.13.5; selected related tests: 134 passed, 1 skipped.
- Full regression grouped by 20 files (21 groups): 413 test files, 2620 cases, 2613 passed, 0 failures, 0 errors, 7 skipped. All groups exit 0. Summed process elapsed time 186.98s (not wall time). See `rc241_completion_regression/summary.json` and JUnit/log files. Tests include mocked classifier outputs and actual FFmpeg decoding where available.
- Actual ONNX Runtime, Faster-Whisper, Sherpa-ONNX and PySide6 are absent; Hugging Face DNS unreachable. No v2 download, real model evaluation, Windows/DPI or Portable EXE acceptance has been performed. No real accuracy, DER or speed improvement is claimed. Automatic embedding-based identity splitting and new full character management GUI remain unimplemented; diagnostics only. Audio/visual restoration and document automation from the original roadmap are outside this completion update.
