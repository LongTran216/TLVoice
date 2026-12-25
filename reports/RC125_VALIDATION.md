# RC125 – Acoustic Recall Alignment
- Based on RC124. Optional existing Chinese LocalCTC model validates independent-only hypotheses against original PCM, after normal cue alignment. Only bounded, non-overlapping intervals of at least 80 ms are inserted. No fabricated Whisper confidence values. Unconfirmed candidates remain in coverage report. Existing cues preserved.
- CTC automatically attempted only for Chinese and when compatible local files exist. Model absence or inference failure is logged and reported; no new dependencies or automatic downloads.
- Tests: see RC125_TEST_RESULTS.txt. CTC recovery integration tested with injected aligner; actual ONNX inference, Windows GUI, real noisy-film recall/CER and full regression not tested.
- Outstanding: per-window checkpoints, stereo, AI separation, within-cue omissions, overlapping recognition windows, interactive review, previous timeline/dubbing backlog. No claim of 100% recall.
