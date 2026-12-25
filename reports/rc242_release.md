# RC242 – Recognition Quality Simplification
Base: RC241 Speaker Intelligence Binary Evidence. Desktop quality menu reduced from eight to five choices. Adaptive, fast, speech_first, speech_first_speaker and manual remain. Balanced and precise are not identical to adaptive/speech_first, but overlap in purpose and are removed from the desktop menu; legacy backend/API modes remain unchanged. Batch remains explicitly available in BENCHMARK_RECOGNITION, never selected automatically by this release. No cache format, model, inference algorithm or dependency changes.

## Audit
- adaptive beam 3 heavy/4 light; selective verification with recall and gap recovery enabled.
- fast beam 2, normalized workspace disables gap recovery, independent reports, consensus and precise alignment.
- balanced beam 4 heavy/5 light; similar selective recall to adaptive, but different primary beam and non-recall gap path; no demonstrated quality/speed advantage on target hardware.
- precise beam 6, patience 1.3; speech_first uses the same primary policy but guarantees speech-map attempt even without recall. Desktop retains speech_first as deep choice.
- speech_first_speaker additionally releases Whisper and runs Sherpa for speech regions/boundaries; not a gender classification mode. Keep separate for difficult speaker transitions.
- manual preserves explicit beam.
- batch uses adaptive policy and is skipped if speech_first active; default recall_auto + gap recovery triggers speech_first. Also skips return_words, cached primary, or resource/duration limits. choose_batch requires 35–300s, >=2 threads, available RAM >=4 GiB for tiny/base/small or >=6 GiB for heavier models. Batch 4 only for light model with >=8 GiB and >=4 threads, otherwise 2. Invalid output, memory pressure and supported exceptions trigger full sequential fallback. Batch removes unsupported/effectively different hallucination/context options; heuristic checks are not proof of recall equivalence. No real batch throughput result in RC156_VALIDATION.md. The previously supplied 527-second video exceeds the duration limit.
- CPU/precision GUI preset application now restores recall_auto explicitly, preventing inherited off/filter mode from disabling intended verification. UI tooltips describe retained modes and CLI-only experiment.

## Controlled benchmark (Windows)
Use a 35–300-second clip with manually verified reference SRT/ASS as supported by acceptance harness, same model/configuration and hardware. Do not use --recall for batch A/B (it routes to speech_first). Run:
```
.\BENCHMARK_RECOGNITION.bat run "D:\clip.mp4" "D:\reference.srt" "reports\adaptive.json" --model small --language zh --mode adaptive
.\BENCHMARK_RECOGNITION.bat run "D:\clip.mp4" "D:\reference.srt" "reports\batch.json" --model small --language zh --mode batch
.\BENCHMARK_RECOGNITION.bat compare "reports\adaptive.json" "reports\batch.json" --compare-batch
```
Inspect batch_status=accepted, quality_gate=passed, speedup, RAM peak and output manually. Repeat on representative clips. A fallback/skip is not a batch speed result. A passing gate is not by itself proof of faster processing. No real-model speedup claimed.

## Verification and scope
Linux/Python 3.13.5: first selected suite 88 passed; second suite 46 passed (overlap four new tests). Full suite attempted, timed out at approximately 24%+ without final result; not certified. PySide6/Windows and real AI benchmarking not performed. Previous RC241 binary/voice classifier retained; embedding-based speaker cluster splitting and v2 model-real validation still outstanding, not implemented here. Earlier restoration/document/automation roadmap remains outside this targeted release. No claim of full production acceptance.
