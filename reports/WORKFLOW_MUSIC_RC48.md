# RC48 – Smart Music Workspace
- Automatic duration, default on: offline lyric-unit count, BPM, arrangement length and style presets; approximate 4/4 musical structure, not an AI prediction. Manual duration remains available. Empty lyrics use an instrumental-style estimate. CJK characters are counted individually.
- Eight named genre presets plus custom; preset selection explicitly sets caption and BPM.
- Automatic CPU/RAM policy selects 30/60-second segments, safe VAE, 8 steps; detail option uses 12 experimental steps. Low-memory override remains manual only. No new model or dependency.
- Compact form hides vocal fields in instrumental mode; engine parameters in collapsible area. Summary shows target duration, segment count and estimated PCM size. Checkpoint restoration switches to manual settings and reloads saved values; existing backend validation remains authoritative.
- RC47 quality gate, long music, cancellation, checkpoint and crossfade unchanged. No latent continuation, reference audio, or source separation implemented in this release.
- Validation: 56 selected tests passed on Linux Python 3.13; Python 3.11 grammar checked on 135 source files. No Qt installed, no Windows/Python 3.11 runtime or native model inference verified. Full regression suite not run.
