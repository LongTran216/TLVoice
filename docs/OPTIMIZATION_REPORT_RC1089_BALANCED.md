# VNVoice — Balanced Optimization RC1 (source audit of RC1089 archive)

**Input archive:** `VNVoice_RC1089_Original_VieNeu_TTS_Audit(1).zip`  
**Archive label:** RC1089  
**Embedded project metadata:** `vnvoice` version `18.0.268rc1086`  
**Target profile:** balanced stability / quality / speed; constrained 8 GB RAM and GeForce 940MX DDR3.

## 1. Scope and provenance

The archive contains 6,774 ZIP entries (about 34.2 MB uncompressed). The source package contains 516 top-level Python modules; `tests/` contains 1,327 Python test files. The archive label and embedded package version do not agree. This build preserves the embedded version and records the discrepancy rather than silently relabeling the source.

The original archive was extracted to a separate working copy. The original ZIP was not modified. No user configuration, model, voice sample, database, or media asset was copied into the optimized build.

## 2. Structural findings

- `src/vnvoice/main.py` is 930,864 bytes. It is a substantial maintenance and change-risk hotspot. It was not split automatically because the file contains GUI behavior and callback wiring where blind extraction can break startup and signal ownership.
- Other large modules include `subtitle_dubbing.py`, `subtitle_ai.py`, `character_director.py`, `video_recovery_controller.py`, and `long_video_composer.py`.
- No exact-content duplicate was found among the 516 top-level `src/vnvoice/*.py` modules in the SHA-256 scan.
- The simple AST scan found no unresolved level-1 relative-import targets among top-level package modules. This is not a complete import graph or proof that no runtime import cycle exists.
- `reports/` contains about 22.8 MB of historical report material. It is development/audit history, not a runtime cache. It was retained; deleting it would reduce traceability rather than improve runtime performance.
- The project already has resource coordination, model leases, TTS memory admission, idle model release, task lifecycle, cache eviction, and checkpoint recovery. Creating a second independent scheduler or cache manager would increase contention and conflict risk.

## 3. Changes in this build

### Added read-only runtime diagnostics

Extended the existing `vnvoice.runtime_diagnostics` module (preserving its existing FFmpeg discovery/configuration functions) with:

- `collect_runtime_diagnostics()` — RAM, process RSS, CPU budget, disk snapshot, model-scope counters, cache counters, TTS policy summary, optional-library availability, package versions, and Python compatibility status.
- `write_runtime_diagnostics(path)` — writes JSON through a temporary file and atomic replace.
- CLI options `--json` and `--save PATH`.
- Project entry point `vnvoice-runtime-diagnostics`.
- `RUNTIME_DIAGNOSTICS.bat` to save a diagnostic snapshot to `reports/runtime_diagnostics.json`.

The diagnostics path does not load models, download files, initialize CUDA, or change user settings. GPU/NVENC capability is intentionally not guessed from Python package presence.

### Added balanced Windows launcher

`RUN_BALANCED.bat` sets UTF-8 environment variables, disables tokenizer parallelism, selects `UV_LINK_MODE=copy` to avoid uv hardlink fallback warnings on cross-volume caches, and launches the existing `uv run vnvoice` entry point. It does not force CPU thread counts or override the in-app performance profile.

### Added tests

`tests/test_rc1089_runtime_diagnostics.py` covers JSON serializability, read-only snapshot output, and atomic report writing.

## 4. Existing architecture retained intentionally

The following components remain separate because they own different lifetimes or data:

- `tts_memory.py`: RAM admission at safe inference boundaries.
- `tts_idle.py`: idle VieNeu SDK retention and disposal.
- `model_lease_policy.py`: idle retention policy.
- `resource_runtime.py`: process-local model admission and CPU budget.
- Specialized caches: decoded audio, narration content, OCR regions, speaker embeddings, timing review, and other domain data.

They are not proven duplicates. A future consolidation should begin with an explicit dependency/ownership map and concurrency tests, not file deletion or renaming.

## 5. Verification performed in this build environment

### Passed

- Python bytecode compilation: `python -m compileall -q src` — passed.
- Focused regression selection across runtime, TTS memory/idle handoff, task lifecycle, cache hardening, GPU/ASR/OCR integration boundaries, translation, atomic storage, audio integrity, FFmpeg manager, and production audits: **161 passed in 16.40 seconds**.
- The diagnostics-specific and runtime/TTS/task/cache focused group was also run independently: **60 passed in 7.09 seconds**.
- The original archive includes historical RC1086 integrity logs reporting 208 regression tests passed, 125 additional tests passed, and syntax checks across 2,012 Python files. These are historical source reports, not tests rerun in this build.

### Not verified / environment limitations

- Full `pytest -q` exceeded the available 300-second execution window.
- Full `pytest --collect-only -q` exceeded the 180-second window; the partial collection output showed the suite was still collecting.
- This build environment runs Python 3.13.5, while `pyproject.toml` requires Python `>=3.11,<3.12`. The project-supported Python 3.11 runtime was not available locally.
- `uv lock --check` could not complete because uv attempted to download the pinned Python 3.11 build and outbound network/DNS was unavailable. No dependency lock update was made.
- PySide6, VieNeu, ONNX Runtime, faster-whisper, and Piper are not installed in this environment. Therefore GUI launch, real TTS audio, ASR model inference, OCR model inference, NVENC, and 940MX behavior were not exercised here.
- No performance improvement percentage is claimed. A valid before/after benchmark must run on the target Windows laptop with the same model, input, and profile.

## 6. Windows acceptance checklist

Run from the extracted optimized folder using Python 3.11:

1. `uv sync --extra tts_vieneu --extra subtitle_offline --extra ocr --extra test` (install only the extras actually used).
2. `RUNTIME_DIAGNOSTICS.bat` and inspect `reports/runtime_diagnostics.json`.
3. `RUN_BALANCED.bat` and confirm GUI startup and task dashboard status explanations.
4. Run a short TTS task, a long/checkpointed TTS task, and a resumed TTS task while observing Task Manager RAM and the generated task history.
5. Run ASR, OCR, translation, audio export, and video export separately, then test a controlled mixed workload.
6. Verify NVIDIA driver, `nvidia-smi`, CTranslate2 CUDA, ONNX providers, and FFmpeg NVENC independently. Do not infer GPU acceleration from the presence of a GPU alone.
7. Compare median runtime, peak process RSS, available system RAM, and output-quality checks against the original build.

## 7. Rollback

The original ZIP remains untouched. To roll back, close VNVoice and run the original extracted project. Do not copy databases, preferences, model directories, or generated cache files between the two builds during the first comparison.

## 8. Next high-value engineering work

1. Split `main.py` incrementally by UI ownership boundaries, with signal/callback regression tests after each extraction.
2. Add structured pause telemetry (available RAM, admission threshold, model state, checkpoint identifier) to task history while keeping user text/audio private.
3. Build a repeatable Windows benchmark harness for TTS, ASR, OCR, translation, audio, and video on the actual 8 GB / 940MX machine.
4. Only after measurements, consolidate cache policy interfaces; retain specialized cache implementations where data ownership differs.
