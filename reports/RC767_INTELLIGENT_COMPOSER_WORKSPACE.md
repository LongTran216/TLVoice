# RC767 – Intelligent Composer Workspace
- Split workspace: source lists on left, on-demand preview and scrollable settings on right, export footer.
- Single lazy Qt media player; source clip muted to reflect discarded original audio, chapter audio and encoded sample can be played separately. Seek, pause, stop and external fallback. No background proxy generation, autoplay or thumbnail scanning.
- Internal preview is disabled while queue is active or nonempty; cleared before queued worker starts and when workspace hides. External player is outside queue control.
- Separate last preview and last production output paths. Existing 20-second sample and composer encoding unchanged.
- Tests: 29 passed in 21.20s (6 new AST/mock lifecycle checks and existing FFmpeg composer tests). Compile check passed. PySide6 absent on Linux; actual Qt playback, DPI, memory and Windows CPU contention not measured. No automatic composed timeline playback, no new compression engine or resume. Source ZIP only.
