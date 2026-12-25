# RC326 – System Font Workspace

Base: RC325. User requested removal of subtitle style template management.

- Removed three buttons and four UI-only methods for save/load/library/apply.
- Retained native QFontComboBox and font/style preview/export connections; added tooltip.
- Kept legacy standalone preset modules and user preset files untouched for compatibility; no UI access.
- No engine or dubbing changes, no dependencies added.
- 139 selected tests passed; 810 Python files parsed. GUI Windows, full suite, real model inference and Portable not verified. Other RC325 backlog remains; no ASR speed claims.
