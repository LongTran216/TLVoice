# RC686 – Compact Command Workspace

- Base: RC685 source.
- Task workspace: four equal natural-size commands, left aligned, responsive grid; duplicate stop removed because persistent global dock already exposes request_cancel. Global stop disabled when idle or cancellation requested.
- Role binding: five commands in one responsive grid; existing source/sample listen menu, next cue and management menu retained. Review/lock dialog differs from direct bulk lock/unlock; both remain. Refresh of role binding differs from full library scan; both remain.
- Source tools: three direct commands, no stretching to pane width.
- Selected cue: apply, listen, regenerate in a single responsive grid, no full-width final button.
- Recognition button styling: reduced padding and border radius for primary/secondary controls.
- Geometry uses natural font metrics, 5px spacing, balanced column count; no fixed pixel button width chosen by developer. Does not change ASR/TTS algorithms.
- Existing static tests updated to reflect intentional layout replacement; stale role guard mock updated to match RC669 implementation. New pure geometry and static routing tests, optional offscreen Qt geometry test.
- Selected regression: 34 passed, 1 skipped. Qt unavailable; no GUI runtime or Windows DPI acceptance. No full-project regression or ASR benchmark. Other application tabs not comprehensively redesigned.
- No new model or dependency.
