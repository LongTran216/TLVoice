# RC36 — Studio Theme Library
Base: RC35 Shell Edge & Workspace Geometry. No AI/model or dependency changes.

- Eight new palettes alongside three legacy presets; existing theme preferences preserved.
- Settings > Giao diện: immediate preview on theme selection, eight editable hex fields and Qt color picker, JSON v1 import/export, persistence with existing Save Settings action.
- Custom input validates hex format and 4.5:1 foreground and muted text contrast on four surfaces. Accent foreground adapts black/white; hover/pressed colors preserve contrast. Progress and media fills adjusted for legibility. Imported theme file contains only color data, limited to 64 KiB.
- Shared shell, recognition controls, navigation icons, palette, media transport and timeline chrome updated. Timeline subtitle blocks, selection/playhead and other semantic colors retained. Existing QSS geometry and RC35 edge tests retained. Some specialized drawing/legacy styles remain, especially media overlays; complete visual parity requires native Qt inspection.
- Expanded VERIFY_WORKSPACE theme-switch checks for all built-in presets. Native Qt/Windows not executed in this environment (PySide6 unavailable). No real-model or installer tests implied.
- Default remains Graphite for compatibility. Select Obsidian Gold for the proposed premium appearance. Custom palette is one saved profile; export JSON to retain multiple profiles.
