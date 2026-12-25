# RC235 – Performance & Quality Acceptance
Base: RC234. No new dependencies or changes to AI inference defaults.

- Exact Levenshtein scoring reuses the existing bit-vector algorithm after removing identical edges. 500 deterministic randomized Unicode pairs (including empty strings and common edges) compared against the previous dynamic-programming implementation.
- Reject nonfinite, negative or boolean benchmark metrics and nonpositive elapsed/RTF values before A/B comparisons; reject nonfinite or boolean cue boundaries. CER can legitimately exceed 1.
- Optional `--tests --test-shard-size 20` in VERIFY_PRODUCTION.bat runs groups of test files in fresh processes and isolated data profiles, saves per-group status/logs, and continues after ordinary failures/timeouts. Interrupted runs preserve progress in the report; no automatic resumption. Default remains a single full pytest process. Grouped results are not a substitute for testing interactions across the entire suite.
- Update package and Portable candidate names to RC235.

Verification: 128 selected tests passed (6.77 s), including RC220–235 regression files and acceptance tests; Linux/Python 3.13.5. Compileall succeeded. Synthetic 2,000-character scoring benchmark, five repeats, median 561.872 ms (old) vs 0.184 ms (new), both distance 3. First new timing includes lazy import overhead. This is a deliberately near-identical text case, not a representative end-to-end benchmark or AI speedup. See raw logs in this folder.

Outstanding: whole-suite run, Windows 11 Python 3.11/Qt/DPI, true ASR/TTS/diarization inference, human-labeled acceptance, offline Portable build, shared model/cache lifecycle, phase-aware ETA, manual library scans off GUI, prior audio and recognition optimization. No production certification claimed.

Windows command (replace WAV path with actual speech; output folder must not exist):

`VERIFY_PRODUCTION.bat --output reports\rc235_windows --tests --test-shard-size 20 --timeout 900 --models --speech "D:\sample.wav"`

For labeled recognition A/B use existing BENCHMARK_SUITE.bat tooling. No automatic model downloads added.
