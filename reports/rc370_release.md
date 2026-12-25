# RC370 – Production Recovery Quality

## Scope implemented
- Vectorized 100 ms nonzero PCM activity masks for music gap scanning, emitting contiguous runs rather than looping over every frame. Exact nonzero rule, sample ranges, final partial frame, and cancellation at 10 s boundaries preserved. Does not classify singing vs accompaniment; does not change ASR inference, recovery policy, or existing recovery checkpoint epochs.
- `BENCHMARK_RECOVERY.bat` compares reference SRT against the same media's subtitle export before and after recovery. Computes normalized CER, global temporal coverage and per-reference-cue temporal coverage, uncaptured reference row indices, newly covered/uncovered counts, coverage changes and optional time ratios. No extra model or inference.
- Only human-verified reference text/timecodes for the same version of the media and same language should be used. Coverage alone does not measure correct transcription; repeated/split/merged text may not match boundary subset. User-provided times are not measured by the tool. Punctuation-only and empty cues are excluded from this benchmark.

## Windows command
```powershell
.\BENCHMARK_RECOVERY.bat "D:\Video\reference.srt" "D:\Video\before.srt" "D:\Video\after.srt" --duration-seconds 180 --primary-seconds 120 --recovery-seconds 30
```
Numbers in this command are illustrative. Replace with measured values. Optional time arguments can be omitted. Export after applying only accepted proposals; use original-language SRT, not translations. Output is JSON; no file is overwritten. Test warm and cold cache separately, keep identical model/configuration, record version, CPU, available RAM, media, mode, and wall time.

## Verification
- 34 selected tests passed; broader RC360–RC370 and quality tests: 92 passed. Final benchmark refinement: 13 tests passed.
- Microbenchmark: seeded float32 160,000-sample PCM (10 s), 2 s zeros, median of 9 x 200 calls. Prior loop 0.304351 ms, vectorized 0.054304 ms, identical output. This is not an end-to-end speedup. Actual timings vary by machine.
- Version verifier passed 18.0.6rc370. No new dependency or model. No measured real Whisper, Sherpa, VieNeu, Demucs model inference, Windows GUI or Portable Offline validation. Linux Python 3.13.5 test environment differs from target Windows Python 3.11. Remaining quality and native AI performance objectives are not complete.

- Full project pytest: 3460 passed, 7 skipped in 195.09 s; final benchmark module also covered by 92 selected regression tests. Six protected TTS/dubbing modules byte-identical to RC369.
