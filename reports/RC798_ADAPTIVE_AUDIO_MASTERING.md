# RC798 – Adaptive Audio Mastering

Opt-in per-chapter integrated LUFS measurement using FFmpeg loudnorm analysis, followed by bounded linear gain (±12 dB, requested target −24 to −16 LUFS, default −19) and a sample-peak limiter at −1.5 dBFS. Silent or unmeasurably short chapters retain zero gain. Measurement and conversion use the requested channel layout. The normalized WAV/RF64 path is reused even for single-chapter input when enabled. Cache identity includes conversion arguments including gain. Preview measures only the consumed prefix, so its gain can differ from final export. Mastering analysis currently runs again on subsequent exports even when the normalized chapter is cached. Ducking ratio is user-selectable; default 8 retains previous behavior. No new dependencies.

## Tests
27 passed in 15.93s, including five new tests. Synthetic 1.5-second chapters at amplitudes 0.05 and 0.2: measured −29.75 and −17.75 LUFS, gain +10.75 and −1.25 dB; output RMS gap 0.01038 dB. Silence retained. RC797 ducking regression −22.30 dB. See rc798_regression.log.

## Limits
Not final-output LUFS certification: gain caps, limiter, user volume, music, AAC and short duration may change final loudness; true peak measurement informs gain but sample limiter is not a true-peak output guarantee. No seamless crossfade looping, no loudness-measurement persistent cache, no automatic music balance, no multi-hour benchmark, no Windows Qt runtime acceptance or full application regression. Source archive, not standalone runtime.
