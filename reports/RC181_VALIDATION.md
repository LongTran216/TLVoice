# RC181 validation
- Base: RC180 source ZIP.
- Targeted first run: 41 passed in 5.32s (before final refinements).
- Final targeted regression: 165 passed in 10.64s, 0 failed. Five new tests in `test_rc181_recognition_optimization.py` contains five test functions.
- Wider regression: timeout after 64%, no failure marker in captured partial log. Not a full regression pass.
- Benchmark: synthetic long subtitle planning, 1800 visual and 900 speech rows, 3 runs per version. Exact plans and audit equivalent; median RC180 689.28 ms, RC181 17.15 ms. See `rc181/planning_benchmark.json`. Measures CPU planning only, not recognition inference.
- Warm omission CTC cache and denied independent Sherpa test forbid PCM reads. Mocked inference, no real model performance claims.
- Linux runtime. No Windows GUI, native model or portable packaging acceptance.
