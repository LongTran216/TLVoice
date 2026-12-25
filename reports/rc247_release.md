# RC247 – Binary Voice Evidence Recovery

Base: RC246 Adaptive Acoustic Intelligence. Target: reduce unnecessary abstention in binary acoustic voice casting without forcing labels. Screenshot: 33 unknown, 16 male, 49 female (98 cues; 33.67% unknown). New video not supplied. No ground truth on either video.

## Changes
- Binary decision shared by GUI and autonomous pipeline. RC246 rejected all voiced durations under 800 ms. RC247 accepts 550–799 ms only with one VAD span, >=0.95 classifier score, non-ambiguous named Sherpa speaker and support >=0.85, no competing speaker, valid timing. These thresholds are heuristic, not calibrated accuracy.
- A cue with long pauses is accepted only with >=800 ms speech, all eligible windows agreeing >=0.95, coverage of every VAD span (no short skipped span or cap-induced skipping), no competing speaker or conflict. Existing long clean cue policy retained. No inference added for this policy change. No F0 fallback, identity or gender claim.
- GUI cue tooltip includes explicit policy reason. Cache version changed. Model weights unchanged. Portable executable names synchronized.
- `scripts/audit_speaker_binary.py` runs actual Sherpa and chosen installed ECAPA model with Silero VAD and compares RC246/247 policy on same raw votes; coverage is not accuracy. JSON output is exclusive create. No download. Example: `.venv\Scripts\python.exe scripts\audit_speaker_binary.py --media "D:\video.mp4" --subtitles "D:\test.ass" --variant v2 --speakers 0 --output reports\speaker_audit_rc247.json` (FFmpeg on PATH, or --ffmpeg absolute path; Sherpa also requires FFmpeg configured).

## Actual sample diagnostics
Old Douyin MP4 and test(5).ass: 149 cues. FFmpeg mono 16 kHz PCM; WebRTC VAD mode 2, 30 ms non-overlapping frames. 18 cues shorter than 800 ms, 20 cues with estimated voiced duration below 800 ms, 12 cues in 550–799 ms, zero with >700 ms interior VAD pauses. WebRTC is diagnostic only, not production Silero. No classification labels inferred. See rc247_sample_vad.json. These 12 are potential candidates, not proven recovered or correctly labeled.

## Verification
419 test files in 21 groups: 2650 passed, 0 failures/errors, 7 skips. Two portable name failures in initial groups 9/10 fixed and groups rerun. 170 passed, 1 skipped in targeted speaker/autonomous/portable tests before final portable name sync. Compilation checked. Linux Python 3.13. No Windows GUI, ONNX Runtime, Sherpa or real inference available. No measured accuracy, DER, or speedup; false label risk must be evaluated using labeled actual speech. No dependency changes. Remaining: actual v1/v2 benchmark, validated clustering split, word-level speaker boundary split, source separation, Windows/portable acceptance. This is a source candidate, not a 100% accepted release.
