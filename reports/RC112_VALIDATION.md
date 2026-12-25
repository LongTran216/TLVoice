# RC112 – Group Timing & Bilingual Safety

- New selected-row shift in Timeline editing menu. Select rows in the dialogue table with Ctrl/Shift. Reject crossing order, worsened cross-selection overlap, locked speaker rows and out-of-bounds positions before mutation. Preserve IDs, text, speakers, position and duration. Update valid bilingual link or refuse stale link. One history operation; no changes to source files.
- Whole-table offset now respects Timeline and speaker locks and updates the bilingual link.
- No new dependencies or main layout change. Group movement via numerical offset, not multi-block mouse drag. Existing single-cue drag and other edit paths unchanged. Structural checks are not acoustic alignment. Worst-case overlap checking is quadratic; large-project performance not benchmarked.
- 70 targeted tests passed, including 10 new tests of group timing and bilingual links. Source AST parse completed. Qt unavailable; Windows GUI, actual AI engines, Gemini, full regression not tested. Full Smart Timeline 2.0, independent bilingual tracks, casting, emotion, dubbing and unified project state remain open.
