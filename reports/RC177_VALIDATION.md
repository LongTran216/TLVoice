# RC177 validation — source candidate, not certified offline Windows release

Base: RC176. Target remains Windows 11 x64 CPU-only Python 3.11, 16GB RAM. Build/test host Linux x86_64 Python 3.13.5.

- Initial full suite: 2011 passed, 10 failed, 6 skipped (101.55s). See rc177_baseline.log.
- Corrected regression group: 40 passed in 4.19s.
- Full suite after fixes and 4 added tests: 2025 passed, 6 skipped, zero failures (107.13s). See rc177_regression.log.
- Subsequent hardening of acceptance probe timeout/tree termination and audit reporting: targeted rerun 10 passed in 4.70s, see rc177_targeted.log. Full suite was already in progress when those changes were made; no second complete rerun after those final runner/audit changes.
- compileall on source, scripts, portable_build successful. No new mandatory dependencies. No original files deleted.

Real runtime defects fixed: partial Batch config and invalid region validation, missing Gemini key preflight on fresh projects, missing no-console flags for two benchmark subprocess paths, duplicate FFmpeg PATH entries, portable EXE build/check RC98/RC97 mismatch. Historical assertions updated for supported online Gemini translation and current compact editor; the old offline translation policy remains removed. GUI smoke script updated to use audio section toggle rather than the retired tab navigation; cannot run Qt here.

Actual acceptance runner test (reports/rc177_acceptance/acceptance.json): INCOMPLETE. Target Python and Windows probes failed (expected on Linux 3.13). Existing environment has a moviepy/Pillow dependency conflict, not established as a VNVoice Windows dependency conflict. Startup imports fail for VieNeu, Faster-Whisper/stable-ts, Sherpa and PySide6. Real model smoke not run; no local models/target environment. Regression probe not requested in this invocation; full suite separately executed as noted above. The source ZIP contains no Windows executable, native packages or downloaded model weights.

Outstanding: real model acceptance, actual Windows GUI/DPI and portable build; Proxy Timeline Switching, Audiobook Timeline, full worker isolation and cross-process evidence cache, complex-background restoration and experimental recognition/narration performance. No experimental mode promoted to default. No real-world inference throughput, RAM or quality claim.
