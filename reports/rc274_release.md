# RC274 – Precision Preview Alignment

- Optional preview-only safe-area rectangle and center guides, responsive to the selected margin and scene aspect.
- Optional drag-only snapping of transformed caption bounds to center or safe edges; 8 viewport-pixel tolerance converted to scene units; frame bounds remain enforced.
- Both options default off, no changes to stored positions merely by enabling guides, ASS export or AI inference. Existing RC273 vertical placement retained.
- 117 selected regression tests passed, compileall passed, static startup scope audit found zero unresolved globals.
- No Qt/Windows visual acceptance or full-suite run; no measured FPS improvement. Guides and snapping settings are session-only. Outstanding timeline optimization, AI resource management and mixer redesign remain open.
