# RC786 – Intelligent Composition Control

Base: RC785. Adds shared portrait horizontal caption safe-area presets (social legacy, balanced, wide) and optional auto-fit. Preferences are stored locally in QSettings and captured in subtitle style snapshots. The same policy controls ASS margins, estimated wrapping and placement, static preview and live guide. Legacy defaults preserved. Portrait autonomous checkpoint revision 786. No new dependencies. Horizontal landscape and vertical-column captions unchanged.

Tests: 87 passed in 3.44s (11 new cases, including two FFmpeg pixel tests); 34 passed in 15.22s (separate export/mixer/autonomous regression). No full suite or Windows Qt acceptance. Font metrics estimated; oversized tokens may overflow, especially with auto-fit off. Safe area is generic, not platform-certified. Snap geometry remains legacy; no freeform crop dragging, font undo, live blur or target bitrate in this release. Preferences are machine-local, not per-project persisted. 
