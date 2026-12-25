# RC378 – Remaining production acceptance gates (Windows 11 / CPU-only / 16 GB)

Do not mark the release certified solely because source tests pass. No additional model or dependency introduced by this release. Use the existing installed models. Close the current app; keep a backup of project and model/library settings, then extract source upgrade. The ZIP is not a self-contained offline binary.

| Area | Prior changes retained | Remaining acceptance |
|---|---|---|
| ASR and missing speech | RC366/367 grouping and budgets; RC369 compatible recovery checkpoints; RC371 legacy uncertain-cue grouping | Same input and model, compare CER and wall time on human-verified SRT. Test cold and warm separately. Confirm unresolved regions and cancellation. Primary Whisper native inference not optimized in RC378. |
| Speaker identity | RC372 contextual guard | Measure speaker assignment and unknown rate with labeled audio, including male/female and short utterances. Primary Sherpa clustering not redesigned. |
| TTS | RC373 CPU budget and timing | Benchmark balanced/performance in separate processes using existing SDK and models. Verify no double audio, natural cadence, output duration; RC282 timing policy unchanged. |
| Long story | RC374 multi-line quote continuity | Review real chapters with narrator, repeated names, pronouns and ambiguous speech. Semantic attribution still incomplete. |
| Workspace | RC375 timeline transaction protection | Real Qt clicks, drag, group move, resize, lock/hide/change source; Preview and Inspector redesign outstanding. Test 100/125/150/175/200% scaling. |
| OCR | RC376 lazy refinement runtime | Cold/warm timecode refinement with real Tesseract/RapidOCR on sample footage. Cold inference performance unchanged. |
| Lyrics | RC377 native word-start WebVTT; RC378 file integrity | Real lyric timing and player compatibility; imported per-word editor metadata, forced alignment, syllable alignment and rendered karaoke not complete. |
| Packaging | Source version and archive integrity | Windows 11/Python 3.11 dependency check, GUI startup, DPI matrix, local model smoke, build and test actual portable offline payload without network. |

## Existing tools (PowerShell, from application root)

```powershell
.\VERIFY.bat
.\VERIFY_PRODUCTION.bat --output "D:\VNVoiceAudit\RC378" --tests
```

For explicitly opted-in local model smoke, use a real local speech WAV and an already installed Whisper model:

```powershell
.\VERIFY_PRODUCTION.bat --output "D:\VNVoiceAudit\RC378_models" --models --speech "D:\Voice\sample.wav" --model medium --tests
```

Use a new output folder for each run. The script records source version/fingerprint, OS/Python, dependency status, startup, optional tests/model probes, DPI and integrity. Missing/skipped probes make acceptance incomplete; offline environment flags are not network isolation. No automatic certification is produced. Existing SDKs may require their existing assets to be present.

Use `BENCHMARK_RECOVERY.bat` (RC370) with original-language reference/before/after SRT and actual measured primary/recovery durations, and `BENCHMARK_TTS.bat` (RC373) with separate CPU profiles. Do not equate coverage with transcription correctness or mocked call reduction with real inference speedup.
