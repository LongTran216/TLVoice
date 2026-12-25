# RC234 – Intelligent Workspace

Base: RC233. No new dependencies. Existing inference defaults remain unchanged until a user explicitly applies a preset.

- Task Center: move SQLite history, RAM/disk probes and child process RSS collection to a single-flight read-only daemon worker. Poll from existing 1.2 s GUI timer; ignore results with a different export directory or active-state key; retry failures. Qt updates remain on main thread. The first snapshot can appear one timer tick later.
- Show measured initialization/wait and elapsed execution separately in task summary; no speculative ETA from weighted stages.
- Add CPU balanced ASR preset, selecting first locally ready model in medium/small/base/tiny/turbo/large order, preserving source language, adaptive mode, balanced alignment, coverage and resume enabled; independent verifier and automatic consensus rewriting disabled. Explicit preset application only. Large fallback is not a guarantee of RAM fitness.
- Existing Chinese precision preset preserved; validate all combo choices before changing settings. Preset selection still reads model inventory synchronously.
- Update project version and Portable candidate names.

Verification: 104 selected tests passed (2.31 s), Python/Linux; compileall succeeded. Worker tests use blocked collectors and mocked resource probes; no Windows Qt/DPI acceptance, model inference benchmark, full suite or Portable build. No measured GUI latency or inference speedup claimed. Remaining work: reliable phase-aware ETA, shared model/cache lifecycle, manual voice library scans off GUI, actual AI benchmarks, native GUI acceptance, prior audio/recognition quality backlog.
