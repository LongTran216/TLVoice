# RC316 – Production Performance & Stability (resource hardening candidate)
Base: RC315. Scope is shared task runtime, cancellation and resource telemetry. No dependency/model additions. All inference, media, story, voice, editor and dubbing implementation files unchanged. AI local remains hidden. Not a production acceptance release.

## Changes
- ResourceHistory rejects oversized/nonfinite/negative numerical fields without float overflow; handles recursive malformed JSON; projects only recognized record fields. Forecast requires at least three RAM samples (legacy count fallback). Historical prediction remains advisory, not per-workload or guaranteed RAM demand.
- PerformanceMonitor independently captures available RAM and process-tree RSS. Partial tree observations counted separately and excluded from peak RSS; if no complete observation exists, peak is null. Sampling is best effort and still not an exact peak or unique physical memory measurement.
- GUI task scope checks cancellation after resource forecast/preparation and after monitor startup. Optional monitoring startup failure no longer fails the underlying job. Heartbeat thread startup failure handled inside job failure transition, joining only a started thread.
- Model scope rechecks cancellation before and after preflight, avoiding unnecessary RAM admission/recovery after cancellation. Does not forcibly stop a native inference already in progress.

## Verification
- 7 new tests: malformed history, partial RSS, independent RAM/RSS, RAM sample eligibility, cancellation during model preflight, optional monitor failure, cancellation during GUI forecast and slot reuse.
- 295 selected regression tests passed (15.19s), including RC290–316, resource/lease, job and execution tests. First 45-test group also passed (overlapping, not additive).
- Full pytest collection: 3134 tests. Full run timed out at approximately 20% within 200-second tool limit, no final summary; cannot claim full pass. Partial log included. PySide6/ONNX Runtime absent; native AI, Windows 11 GUI/DPI and Portable Offline not verified.
- 796 Python source files AST parsed. Compared each baseline archive file against new source: only four shared runtime implementation modules, version metadata and changelog changed; all other baseline files preserved byte-for-byte. New tests and reports added.
- No end-to-end speed/RAM benchmark performed; no claimed improvement in native model throughput or maximum memory consumption.

## Remaining scope
Unified cross-engine resource manager and measured CPU/RAM scheduling, full regression, real inference ASR/OCR/TTS/Sherpa, 500 reviewed story labels and unified evidence/scene solver, GUI/Inspector/typography/preview, controlled media recovery and encoder improvements, Windows DPI and Portable Offline. These remain unaccepted; no claim of completion. Next milestone should prioritize reproducible end-to-end benchmarks and resolve runtime/recognition/voice issues from those measurements rather than additional microbenchmarks alone.
