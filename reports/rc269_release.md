# RC269 – Professional Context Inspector

Base: RC268. Cue editing uses two-column action layout and vertical scroll; content and track views are mutually exclusive. Background timeline updates no longer force the active Inspector tab to Content. Existing explicit track selection still opens Content. Original audio preview shows actual volume percentage and dynamic mute/unmute action. Narration reports missing/empty files and size for available files; availability is not media validation. Track details refresh on existing Timeline updates. No additional AI inference, no changes to timecodes or cue coordinates. Version and Portable EXE names updated.

Validation: 107 selected tests passed (4.54s), four new tests; startup scope audit zero unresolved globals; compileall passed. PySide6 unavailable, no actual Qt or DPI verification. No full regression or model benchmark. Broader mixer, subtitle style, render and AI execution optimizations remain outstanding.
