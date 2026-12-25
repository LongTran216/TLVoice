# RC232 – Deep Recognition Optimization
Base RC231; version 18.0.6rc232.

- Each EvidenceCache instance retains up to 32 validated results by exact serialized key, including negative CTC results. This avoids duplicate inference and disk lookup in a stage even when checkpoint persistence is disabled. No global cross-source reuse. New `independent_memory_hits` and `ctc_memory_hits` counters in stage reports. Existing disk-hit counters unchanged. CTC stored bounds are immutable tuples.
- Preserve InterruptedError during disk cache lookup instead of treating it as an I/O cache miss.
- Reject truncated PCM reads before independent Sherpa confirmation, CTC gap recovery and CTC omission recovery. Reject nonfinite/out-of-source independent regions and overlapping or unordered recovered sentence groups. Preserve original rows.
- Update version and Portable executable naming to RC232; no binary build or new dependencies. Existing disk cache keys and AI inference options unchanged.
- 89 selected tests passed on Linux Python 3.13.5; see rc232_selected_tests.txt. Includes six new parametrized test cases and selected previous recognition, audio, storage, task and resource tests. Source compileall passed. Tests use fake recognition models, not native inference. No end-to-end speed/accuracy claims. Full suite, Windows 11 Python 3.11, GUI/DPI, actual models and Portable Offline acceptance outstanding.
- Remaining: system-wide adaptive resource admission, model lifecycle beyond regional ASR, central cache management, GUI library I/O, workflow ETA, deeper recognition/verification profiling, real AI benchmarks, production acceptance. RC233 next: adaptive audio intelligence.
