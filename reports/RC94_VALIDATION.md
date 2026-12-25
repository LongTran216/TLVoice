# RC94 – Speech-First Recognition Engine

Base: VNVoice_18_Smart_Translation_Workspace_RC93_Source(1).zip; SHA-256 ba1e9b6344a9d5511365c6e12e2ba1dca8b0d7c3293427e3128cc7dfee9c85a3 (see actual hash in packaging audit). Version 18.0.6rc94.

## Implemented
- Opt-in Whisper Speech-First modes: VAD-first and VAD + Sherpa. Original default and other engines unchanged. VAD windows 60s with 2s overlap on each side, speech padding disabled at detection and added at planning (250ms). Merge nearby spans within 2s, maximum chunk 25s, no silence removal or time compression. Prefer disjoint speaker-turn gaps when splitting long groups. Absolute sample offsets restored to segment and word timestamps. Auto language uses longest available chunk first.
- Existing Sherpa worker processes decoded PCM before Whisper, its own filtering/decoding remains. Union VAD and speaker evidence, no automatic speaker assignment. Missing Sherpa models cause explicit error. Empty VAD map falls back to existing Whisper path.
- No additional word-based splitting in Speech-First. Retain silence checks, existing optional CTC and energy refinement; not a new semantic sentence algorithm. Existing limited retry and recovery retained; gap recovery uses map when nonempty (16 candidates, existing 180s/30% budget and two passes). No automatic guarantee that every short cue is valid or every missing region is recovered.
- Per-chunk checksummed checkpoints plus existing primary/retry/verified stages. Cache key includes source PCM, model metadata, version, settings, map and preferred boundaries. Recomputes VAD map on resume; Sherpa uses existing result cache. New checkpoint files participate in LRU cleanup.
- Coverage audit after ASR and alignment, before OCR fusion, flags uncovered speech evidence >=200ms. Logs, coverage.json under ASR cache, and quality center when launched from GUI. Evidence is not ground truth. No transcript in quality center. Removed duplicate session autosave before automatic subtitle export.
- Preserved Gemini RC93, Timeline UI, old recognition modes, Python 3.11 and dependencies. Updated portable naming only.

## Validation
Full pytest on Linux/Python 3.13: 1509 passed, 6 skipped, 63.41s. 11 new tests. Python 3.11 grammar checked for 447 Python files. Tests cover mocked VAD/ASR/Sherpa, grouping, offsets, map reuse, cancellation and checkpoint recovery. No installed faster-whisper, sherpa-onnx, onnxruntime or PySide6 in test environment. No true inference, Windows GUI, actual CER/WER/DER/RTF or RAM benchmark. Portable not built/tested.

## Remaining scope
Long continuous speech can require hard 25s cuts; context between chunks not explicitly transferred. No new semantic builder, phoneme model, manual selected-region re-recognition UI, automatic role labeling in Speech-First, fully shared filtered PCM across engines or new Dialogue Timeline/Inspector. Existing Batch/API paths unchanged. RC95+ roadmap remains open. Compare on same source using old Precise vs new Speech-First with manually checked reference. Prefer explicit zh and installed Medium model initially.
