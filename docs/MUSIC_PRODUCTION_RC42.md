# RC42 — Music Production & Performance (CPU experimental)

RC41 user benchmark: Windows CPU Haswell, 4 threads, 30s output at 48kHz stereo PCM16, 149.188s total, DiT 52.754s, VAE 91.512s, peak sampled RSS 1237.46 MiB, minimum available RAM 5880.49 MiB. This validates one 30s synthesis, not all configurations or lyrical accuracy. Input had 216 space-delimited units; duration planning suggests 100s (heuristic).

## Use
Keep `.venv`, `tools`, models and project data. No new dependencies. `VERIFY_MUSIC.bat` checks integrity, not inference. In Studio Âm thanh > AI Music, choose duration 15–180s, language, profile, lyrics, preset, BPM, seed, steps. Lyrics are preserved; density advisory/confirmation is not a guarantee of sung coverage. Default safe profile preserves validated VAE 256/32. Balanced 384/32 and fast 512/32 are experimental, not proven faster; both require 8 GiB available RAM, as does >60s. Safe <=60s requires 6 GiB. Existing 512 MiB runtime guard and timeout retained. The engine may still exceed memory; close other apps. No automatic retry or reduction in quality. Large durations may exceed engine capabilities on a given build.

```
.\BENCHMARK_MUSIC_NATIVE.bat --duration 30 --profile safe
.\BENCHMARK_MUSIC_NATIVE.bat --duration 30 --profile balanced
.\BENCHMARK_MUSIC_NATIVE.bat --duration 30 --profile fast
.\BENCHMARK_MUSIC_NATIVE.bat --duration 100 --song --lyrics-file lyrics.txt --profile safe
```
Use UTF-8 lyrics file; compare same caption, seed, steps, duration, binary and models. First compare 30s profiles before longer songs. `benchmark.json` includes VAE config, lyric density, stage durations when found in log, peak/rms dBFS, clipped sample count and existing metrics. Stage progress is weighted milestones from engine log, not elapsed-time percentage; VAE shows tile count but no fabricated per-tile completion. If log buffering delays display, no guaranteed real-time update. WAV checks do not certify musical quality or pronunciation.

Reference: https://github.com/ServeurpersoCom/acestep.cpp/blob/master/docs/ARCHITECTURE.md (VAE chunk/overlap controls).

Remaining: native Windows Qt test, actual >30s synthesis and profile speed/RAM comparison, pronunciation/lyric coverage evaluation, lyrics generator, stem separation, editing timeline, advanced mastering, unified resource control and portable acceptance. No new model files included. No claim of acceleration until user benchmarks.
