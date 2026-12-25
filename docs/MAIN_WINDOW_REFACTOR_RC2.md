# Main window refactor – RC2

`main.py` remains the application composition root and `MainWindow` controller. Reusable Qt presentation primitives have been moved to `main_widgets.py` and re-imported under their existing names to preserve current call sites.

The extraction deliberately avoids changing signal names, widget construction contracts, media behavior, or task orchestration. The next safe seams are `_video_tab`, `_video_ai_tab`, and `_settings_tab`; extract them one at a time with explicit controller ownership and Qt signal/slot tests.

Do not delete the domain-specific cache modules or merge model leases based only on duplicate method names. Use `reports/rc2_architecture/architecture.md` and `architecture.json` as review indexes, not automatic deletion instructions.
