# RC137 Resource Director – validation
Base: RC136 Completion Quality Review. Version 18.0.6rc137.

## Implemented
- Single fresh RAM snapshot shared by GUI task start audit and CPU budget calculation. Diagnostics likewise reuse one snapshot; no new polling or timer.
- Optional Windows process CPU affinity fallback via existing psutil, retaining previous fallback when unavailable.
- Idle TTS cleanup and explicit release do not import the service if it has never been loaded. Existing process-local model lock and cancellation remain.
- Cache callable signatures at decoration rather than each invocation; use one CPU budget for FFmpeg thumbnail decode/filter settings.
- No additional dependencies, ASR inference, recognition thresholds or GUI layout changes.

## Verification
145 focused tests passed in 4.51 seconds, including five new tests and RC120–RC136 regressions. AST parsed 487 source/test files. New tests cover single sampling, fresh task-boundary snapshots, unloaded/loaded service cleanup, and signature reuse. Windows affinity branch not tested on Windows. No full inference, full suite, Windows GUI, CPU/RAM or end-to-end speed benchmark.

## Open backlog
- System-wide CPU/RAM admission, model lifecycle across subprocesses, dynamic scheduling, cross-configuration production reuse.
- AI speech/music separation, deeper adaptive VAD, OCR-only recall and real-film CER/WER/recall benchmark.
- Casting accuracy benchmark, TTS content verification, partial audio rendering and listening comparison.
- Independent bilingual tracks, resize subtitle region, unified project state, Windows UI validation.
- Complete progress across all engines, full regression, Portable Offline acceptance.
This release completes only the listed resource-boundary improvements, not the entire backlog. No measured end-to-end speedup claimed.
