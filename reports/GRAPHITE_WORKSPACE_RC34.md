# RC34 – Graphite Compact Workspace
- Dark graphite and muted slate-violet accent; light theme matching accent, Creative remains distinct.
- Recognition workflow opens one section at a time, persists selected section and preserves widget values. Old independent open flags are intentionally ignored.
- Reduced card spacing; speaker actions share a responsive strip; title explicitly styled; player actions share header row.
- Added workspace verification for mutually exclusive panels and value preservation.
- Targeted tests: 17 passed, plus 4 passed (2 overlapping); compileall passed. Full regression did not finish within execution limit. Qt/Windows not tested (PySide6 unavailable).
- No model/dependency changes. User may still need to scroll on narrow screens or expanded advanced panels. Remaining backlog unchanged.
