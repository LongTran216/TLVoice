# RC498 – Actual Speaker Acceptance (experimental)
Base RC497. No new model or dependency.

- Existing schema 2 quality export remains compatible. Save it before applying suggestions. After successful application the UI offers a separate optional JSON snapshot of actual cue labels, read back from the table rather than inferred from checkboxes. A save failure is reported separately from application. The snapshot measures the immediate state, not later undo or edits.
- `AUDIT_SPEAKER_IDENTITY.bat reference.json speaker-quality.json --applied speaker-applied.json` scores actual labels against independent human annotations. Without `--applied`, legacy hypothetical scoring is preserved. The actual snapshot must match all baseline rows, source signature, text, timecodes and locks. Changed labels must correspond to eligible proposals, not unrelated edits.
- Duration strata: under 1 s, 1–3 s inclusive, over 3 s. Includes untargeted cues, not just successful proposals. This is cue-level exact identity accuracy, not DER; identity labels must use a shared naming scheme. Ground truth must be independently listened to. Source signature is metadata-based, not a full media hash.
- Existing BENCHMARK_RECOGNITION.bat and speech_benchmark remain available; recognition algorithm, overlap handling and VAD thresholds have not changed. No new ASR performance claim.
- Regression: 911 tests (RC4xx and RC250/262/372/381), 9 new tests; Linux synthetic/mocked tests. GUI, real models, CPU/RAM and real quality remain unaccepted.
