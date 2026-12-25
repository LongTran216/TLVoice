# RC111 – Precision Caption Production

- Shared font-measured caption formatting for Preview, manual export and Editor-originated batch; batch applies formatting after translation and TTS, without mutating source cues.
- Persist layout policy in job configuration; validate range; preserve legacy checkpoint identity when absent.
- Avoid implicit second Qt wrap and cache up to 256 formatted captions; avoid timeline repaint requests when playhead pixel unchanged.
- No new dependencies. Existing UI layout unchanged.
- 42 targeted tests passed (RC100–111, batch, autonomous, timeline math); Python source syntax parsed. Qt unavailable, so actual font metrics, rendering, and Windows GUI were not tested. Batch with explicit caption policy requires running Qt application; standalone CLI cannot run such jobs currently. ASS/libass may differ from Qt, especially bold/font fallback and extreme width. Full regression, real AI and Gemini not tested. Smart Timeline 2.0, full project state, casting and dubbing refinements remain open.
