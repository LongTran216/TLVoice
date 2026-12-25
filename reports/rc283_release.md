# RC283 – Natural Dubbing & Compact Typography
- Default new GUI mode natural: maximum 1.30x fitting relative to selected base speed; bounded audio-only reflow ±350ms, padding/pause recovery, existing clause retry. Unresolved cues block export, previous output retained. Legacy adaptive 3x remains selectable; saved project policies unchanged. No automatic rewriting.
- Vertical word layout uses script-aware approximate glyph widths instead of full em per character. Still an estimate, not real font metrics. Horizontal layout and source text unchanged.
- Tests: 86 selected regression cases, cached synthetic PCM, existing FFmpeg rendering tests; no real VieNeu inference or Qt Windows validation. No full suite. No new dependencies.
