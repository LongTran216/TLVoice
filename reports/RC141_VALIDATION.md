# RC141 – Intelligent Recognition Director
Base: RC140, version 18.0.6rc141. No added dependencies.

## Implemented
- Central policy resolves requested quality independently of recall preprocessing. Fast keeps Beam 2 and skips full recall audit; disabling gap recovery disables full recall audit. Adaptive/balanced preserve their configured beam. Explicit Speech-First and precise retain deep verification when recall is enabled.
- Selective verification for adaptive/balanced: defer existing sentences only with strong word-level confidence, and skip uncovered intervals only when every available PCM view is digitally zero. Nonzero quiet audio still goes through the prior verification pipeline. Deferred intervals are reported, not marked verified. Confidence is not proof of completeness; stereo extraction failure can limit evidence.
- Existing retry logic increases beam on suspicious segments; glossary hints now propagate to that retry. Lazy session model proxy avoids loading Whisper when no actual decoding is needed, including cached verification. Existing RC140 exact-region cache retained. Checkpoint policy identity bumped to avoid unsafe reuse of prior recognition results.
- Default recognition strategy in video workspace and batch dialog is adaptive; status and tooltip explain actual policy. Full deep path remains available. No new UI architecture or source auto-detection.

## Validation
179 selected regression tests passed; 492 Python source/test files compiled in Linux. See RC141_TEST_RESULTS.txt. Tests include mode/beam preservation, selective vs deep verification, zero vs quiet PCM, and previous coverage/ASR/runtime regressions. Mocked inference only; no Windows GUI, actual AI model inference, portable packaging or real-world speed/CER/RAM acceptance.

## Outstanding
Per-chunk initial beam selection based on acoustic analysis, unified budget/priority queue across all verifiers, model reuse across separately queued region edits, source auto-detection and fully redesigned UI are not completed. Existing per-stage budgets remain. RC142 adaptive VAD/speech separation, RC143 forced alignment, RC144 hybrid evidence fusion, RC145 real benchmark remain planned. No measured speed or accuracy improvement on real videos. Selective mode can miss omissions in otherwise high-confidence sentences; use deep mode when completeness is paramount. Other RC140 backlog remains open (see RC140_VALIDATION.md).
