# RC278 — Vietnamese Word Typography & Context Position
- New GUI default for vertical text: auto (Latin whitespace-delimited words, CJK upright glyphs); explicit word and character modes. Legacy stored policies without vertical_unit retain character mode. No linguistic compound segmentation is claimed.
- Multi-column pitch and fit estimate include the longest word width conservatively. Preview and ASS share the plan. Source cues unchanged.
- Position controls moved to Content cue inspector, collapsed initially. Verbose vertical hint moved to tooltip; compact status and tooltip details.
- 203 selected tests passed, including real FFmpeg/libass word render. Startup scope audit 0 unresolved globals; compileall passed. No Windows Qt/DPI or full suite verification. No AI changes. Pending: true word segmentation, exact font metrics, per-character spacing, column alignment, presets, karaoke, runtime optimization.
