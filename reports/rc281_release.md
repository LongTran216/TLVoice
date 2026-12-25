# RC281 – Professional Subtitle Design Director
- Local library in DATA_DIR/typography_presets; opaque IDs; atomic writes; validated RC280 JSON import/export; search, rename, duplicate, delete with confirmation, apply style only.
- Sample preview uses existing vertical layout; illustrative, not full font/effect render. Existing direct import/export retained.
- Corrupt files skipped and retained. No new dependencies. No changes to AI, cue coordinates, text, or timecodes.
- 106 selected regression tests passed; startup static audit 0 unresolved globals; compileall passed. PySide6 unavailable; actual GUI and Windows DPI not tested. Full suite not run. Font measurement, exact preview parity and other roadmap items remain open.
