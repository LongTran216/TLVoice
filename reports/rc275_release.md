# RC275 – Vertical Character Layout
Base: RC274 source ZIP. Implements the clarified request: upright characters stacked top-to-bottom, not a vertical video or a Y position preset.

- Adds Chữ dọc · từ trên xuống dưới in Kiểu trình bày. Existing positional presets renamed Căn Y to avoid ambiguity.
- Shared presentation policy for Qt Preview, ASS, video burn-in and production queue. Source cues untouched; combining Vietnamese accents remain attached; whitespace forms a gap. Plain SRT/VTT/LRC retain original text in this mode.
- Disables word karaoke in vertical presentation copies and effective export style, preserving original settings. Horizontal layout unchanged.
- Hides irrelevant horizontal wrapping controls; displays long-column warning. One column only, no automatic multi-column fitting or Unicode vertical typography. Very long captions may exceed frame; reduce font size or split cues. Font-dependent Qt/libass appearance can differ.
- 129 selected tests passed, including actual FFmpeg/libass comparison of horizontal and vertical ink bounding dimensions. Compileall and startup scope audit passed. No new dependency. Qt Windows GUI and full suite not tested. RC274 outstanding timeline, guide persistence, resource and audio mixer tasks remain open.
