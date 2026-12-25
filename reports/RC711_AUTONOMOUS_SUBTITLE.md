# RC711 – Autonomous Subtitle Intelligence

Base: RC710. Changes in completion_pipeline.py and main.py. On resume with incomplete gap coverage, reopen only recovery instead of discarding all stage state. Preserve pending retiming; invalidate completed deep/retiming when recovery changes the subtitle snapshot, and deep when timing changes it. Fully attempted gaps can skip recovery dispatch using persistent empty evidence even without the separate stop marker; this does not establish silence. Existing review, two-batch limit, and explicit export remain unchanged. Exact-snapshot binding remains unchanged; older valid checkpoints remain readable.

Tests: 77 passed (13 selected test files, including six new tests); Python 3.13 Linux. No model inference, native Qt/Windows test, or whole-suite acceptance. No new dependencies. No measured ASR speed/accuracy improvement claimed. Source ZIP only.

Remaining: semantic accuracy, automatic multi-round content verification beyond existing per-session limits, full-suite and real media benchmark.
