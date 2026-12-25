# RC248 – Contextual Speaker Verification

Base: VNVoice_18_RC247_Speaker_Evidence_Recovery_Source.zip. Version 18.0.6rc248.

## Implementation
- Preserve all RC247 direct decisions. Recover otherwise rejected acoustic binary cues only if a valid single VAD span contains at least 550 ms of speech, the existing direct ONNX label agrees with a strong local profile (score >=0.78), the Sherpa assessment is unambiguous with score >=0.85, and no alternative/overlapping speaker is present.
- Profiles use at least three non-overlapping direct RC247 anchor cues with ONNX >=0.95, each >=1000 ms voiced; original evidence only, never recovered labels. Require same speaker cluster, consistent direct label, no voice conflict, independent anchors before and after target (each gap <=30s). No inference added. Cluster membership is not independently re-verified with an embedding for each target. Thresholds are conservative heuristics, not calibrated probabilities.
- Both GUI full/retry paths and autonomous pipeline use the same reconciliation policy. Retry has only the evidence actually reanalyzed, so recovery requires enough anchors in the selected subset; full classification is recommended for contextual recovery. Existing locks remain protected by the GUI application path. Tooltip reports actual final decision reason. Autonomous checkpoint key changed; raw ONNX cache format unchanged because inference is unchanged.
- Audit script compares RC246 (`previous`), RC247 and RC248 (`current`) on identical model outputs. Optional CSV `--reference` with `start_ms,end_ms,label`, labels `male` or `female`, unique exact cue intervals. Report includes wrong, unknown, accuracy, coverage and confusion on the labeled subset only. Remove unlabelled rows before running. Output file must not already exist.
- Portable version/executable names synchronized, no new dependencies or models.

## Evidence
- Synthetic 400-cue case intentionally constructed with 100 eligible contextual recoveries: 300 assigned under RC247 vs 400 under RC248. Median policy CPU time in 11 iterations approximately 1.00 ms vs 1.62 ms. No model inference; this is neither a real-world accuracy measurement nor an expected percentage improvement. See `rc248_policy_synthetic.json`.
- Previous real sample (old Douyin video, 149 ASS cues) has diagnostic WebRTC VAD evidence in `rc247_sample_vad.json`; no truth labels. No new real model inference performed. External reference template can be populated manually.
- Targeted tests: 192 passed, 1 skipped. 17 RC248 tests. Compilation succeeded. Full regression result recorded separately.

## Limitations
Linux/Python 3.13.5; no ONNX Runtime, Faster-Whisper, Sherpa, PySide6 or installed model files in environment. No proof of real classification accuracy, DER, or Windows/Portable operation. New contextual recovery applies to binary voice mode, not a new combined-mode identity algorithm. No new embedding extraction, automatic cluster split, word-level subtitle split, source separation, visual restoration or v1/v2 model benchmark. These original roadmap items remain unimplemented or unverified. Source candidate, not full production acceptance.

Full regression: 2667 passed, 7 skipped, 0 failures/errors, 123.58 seconds, exit code 0. See `rc248_full_regression.xml` and `rc248_full_regression.txt`.
