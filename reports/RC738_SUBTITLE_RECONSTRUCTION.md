# RC738 – Intelligent Subtitle Reconstruction

Scope: OCR/ASR hybrid reconstruction and recovery, not a replacement ASR engine.
- Exact agreement now uses NFC, collapses whitespace runs and ignores spacing between Han characters only. It no longer erases word or number boundaries or treats compatibility substitutions as exact. Existing similarity scoring is unchanged; differences may remain manual review candidates.
- Shared strong-visual gate for reconstruction, hybrid classification and recovery planning: explicitly non-review, integer count >= 2, finite numeric confidence in [0.85, 1]. Reject malformed confidence instead of accepting NaN/Infinity or raising type comparison errors.
- Mark weak and overlapping evidence as requiring review even when text matches. Materialize iterable visual rows for consistent indexing. Preserve original ASR cues if evidence is insufficient; accepted merges retain outer acoustic boundaries. No model, dependency or inference budget changes.
- 12 new test cases; 308 targeted regression tests passed (14.85s). Includes hybrid/recovery and selected recent release tests. No full-suite, real model, or Windows UI acceptance. No runtime included. Conservative exact matching may defer valid merges involving punctuation or compatibility glyphs to manual review.
