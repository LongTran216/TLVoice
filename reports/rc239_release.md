# RC239 – Professional Media Workspace

- Base: RC238 Adaptive Voice & Dubbing Intelligence.
- Version: 18.0.6rc239. No new dependencies.
- Timeline: interval index preserves original paint order, overlapping cues and active drag rows; hit tests use visible candidates. Waveform merges peaks per screen pixel without discarding maximum amplitude.
- PCM: contiguous maximum reduction replaces scatter accumulation, exact integer bin mapping preserved.
- Preview: stronger source signature for GUI keys; incomplete viewport results permit retry on later request.
- Proxy: user-selectable 360/540/720p, default 540p; retains original timestamp and publication gates. Original remains export source.
- Export: avoid unity-gain narration volume filter; existing stream-copy route retained and tested against actual compressed packet hash.

## Evidence
- 409 test files in 21 groups: 2577 passed, 0 failed, 0 errors, 7 skipped. See rc239_regression/summary.json and JUnit files.
- Environment: Linux-6.18.64-x86_64-with-glibc2.41, Python 3.13.5; PySide6 absent. Real FFmpeg proxy and export tests passed.
- Synthetic 50,000-cue project, 100 viewport queries: 108.011 → 0.214 ms (505.82x); index construction median 15.617 ms. Identical candidate output. Baseline pure linear scan (not complete Qt paint).
- 250 PCM chunks: 13.045 → 10.556 ms (1.24x); identical peak arrays. Not total decode time.

## Limits
Windows 11/Python 3.11 Qt GUI/DPI, playback FPS, native AI model and Portable remain unverified. No new Inspector architecture, thumbnail multiresolution pyramid, undo/redo engine or automatic proxy selection introduced; existing implementations retained. This is a source candidate, not full production acceptance. Synthetic gains are not end-to-end performance promises.
