# RC388 – Smart Workspace Interaction

Base: RC387. Scope: active subtitle selection, explicit timeline/context-menu selection and preview seeking. The selected current row wins; if it is not selected, the lowest valid selected row wins; empty selection resolves to -1. Single-row operations use this same policy. Timeline group drag behavior is unchanged. Existing test doubles and one wiring assertion were updated to reflect the new selection interface; 11 new cases verify policy and callback behavior.

Verification: 227 targeted tests passed; 887 Python files parsed. No PySide6 installed; no native Windows GUI, DPI, playback or CPU/RAM acceptance measurements. Full test suite not executed. No new dependency or model. Source archive only. Professional Workspace remains open for integration acceptance; Intelligent Media Processing and Production Integration are not completed by this release.
