# RC150 – Adaptive Inference Director

Base: RC149 source. No new dependency.

Implemented: task-local shared actual inference ledger for lean Whisper recovery, independent Sherpa confirmation and CTC. Counts actual calls and audio duration; wall elapsed includes lazy model loading and consuming results. Checks before a new call; no preemption. Cache hits do not consume the shared budget. Budget-denied evidence is never persisted as a negative result. Existing per-stage region reservation and RC149 Whisper limits remain. Explicit full CTC bypasses automatic caps; deep policies remain uncapped. Completion status includes shared counters.

For 180 seconds: shared caps 18 calls, 72 input seconds, 117 elapsed seconds; RC149 Whisper recovery still capped at 12 calls/45 input seconds/90 elapsed seconds. Limits are engineering defaults, not measured optimal values.

Validation: 177 selected RC121–RC150 pytest tests passed, 513 src/tests Python files syntax-compiled. See RC150_TEST_RESULTS.txt. New tests cover shared calls, elapsed and audio caps, cache denial, explicit CTC, cancellation, and actual Whisper/Sherpa recovery integration with simulated engines.

Limitations: legacy retry/gap path without lean recovery, Hybrid's separate recovery path, OCR, VAD and primary recognition are not governed by this shared ledger. Explicit full CTC bypasses the cap. No full-suite, Windows GUI or real-model benchmark conducted. The elapsed cap cannot interrupt a running model call. No measured speedup or CER claim. Budget can defer valid speech; retained report entries require review. RC149 checkpoint keys preserved to reuse identical evidence.
