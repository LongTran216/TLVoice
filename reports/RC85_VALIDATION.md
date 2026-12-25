# RC85 – Smart OCR Workflow & Cross-Cue Recovery

## Implemented
- Per-source OCR region history in QSettings, bounded to 32 entries, keyed by resolved file path and stat metadata. Explicit reuse opens the existing region confirmation dialog. Source metadata changes invalidate the entry; not a full content hash and not a cross-episode preset.
- Removal workspace can explicitly import a saved OCR region for the loaded source. Existing removal-mode selection, constraints and timed regions are unchanged; check the mask before rendering.
- Preview seek and sample OCR in the region dialog run in a single background thread; GUI updates on the Qt thread. Controls disabled during a request. Closing discards pending result; an already running subprocess may finish after closing, subject to existing timeouts.
- OCR-guided recovery now supports 2–6 contained, consecutive fragments, at least one short fragment, compatible positions, no speaker/karaoke, no terminal sentence boundary, gaps <=350ms, ordered text fragments and missing characters. Both independent ASR engines must agree as in RC83. Explicit selection required; preserve outer ASR timing and reject stale groups. Existing 16-region/45-second budget retained. New OCR-only cues still have provisional visual timing.
- Portable build and verify executable names synchronized to RC85.

## Validation
78 selected pytest tests passed: RC85, RC84, RC83 (updated unsafe multi-cue example to use conflicting text), RC82, RC81, RC80, video OCR extraction, OCR batch RC7, translation52. Python compileall passed. ZIP integrity checked after packaging.

## Outstanding / limitations
No actual Windows/PySide6 GUI run, ASR inference or complete benchmark of the supplied video in this release. Cross-cue recovery does not establish speaker identity, does not align acoustically, and only handles contained ordered partial text. Full CTC alignment of recovered content, speaker-aware fusion, gender accuracy, multiple/time-dependent OCR regions, reusable cross-video presets, Batch/API parity and portable build verification remain outstanding. Existing recovery report/manual approval and cache/runtime functionality retained.
