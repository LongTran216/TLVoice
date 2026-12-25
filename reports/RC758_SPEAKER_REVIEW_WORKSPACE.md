# RC758 – Actionable Speaker Review Workspace

Based on RC757. User requested actionable speaker report and shorter full-width Restore Session button. This release prioritizes those requests over the earlier Acoustic Reasoning roadmap.

- Report filters by label group, unknown reason and text/row/label search; checkable unresolved unlocked rows; select all eligible or visible, clear, and count hidden selections.
- Existing source audition, navigation, manual role/voice review and explicit scoped binary retry are reused. Retry requires confirmation and revalidates source, cue keys, labels and locks; assigned and locked rows are excluded. No automatic gender prediction or model change. Existing retry still diarizes the video for context before classifying selected cues.
- Guidance explains next actions based on available diagnostics. Missing diagnostics remain explicitly missing; partial retry merges untouched reasons only for exact matching prior snapshot and source signature. Diagnostics are session-local, not reconstructed from historical labels.
- Restore Session retains expanding width; local padding and font-aware height (minimum 28 logical px).
- Regression: 51 passed in 4.43s (targeted). Expanded regression interrupted at approximately 45%, not certified. Linux, no PySide6/AI models; no real GUI, Windows DPI or AI benchmark. Source ZIP, not full offline runtime.
