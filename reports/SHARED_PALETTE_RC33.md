# RC33 — Shared Studio Palette & Layout Balance

Based on RC32 and user screenshot 1619×934. Screenshot showed inconsistent legacy blue shell vs teal recognition controls, cropped header subtitle, wide unused side margins and long speaker options.

Changes: common theme tokens for Dark/Light/Creative, global QSS color overlay (legacy geometry rules retained), recognition styling derived from same tokens, native palette, custom checkbox colors, sidebar icons, media transport and player dock. Recognition cap 1200 logical px; speaker checkboxes reflow; reset scroll on re-entry. No new dependencies or AI changes.

Verification: 16 targeted tests passed (palette contrast, recognition layout contracts, appearance and dock); compileall passed. Earlier full regression progressed beyond 90% with no failure displayed before timeout; no final result and final refinements not covered by completed full regression. PySide6 unavailable in test environment, so native geometry/theme rendering not verified. Existing timeline drawing, video pixels, semantic status colors and other bespoke visual elements not globally recolored. Global color overlay retains some historical QSS; visual consistency across every control still needs live inspection. Run VERIFY_WORKSPACE.bat, VERIFY_DPI.bat, VERIFY.bat on Windows.
