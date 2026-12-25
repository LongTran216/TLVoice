# RC282 – Compact Position Workspace
- Removed the nine anchor buttons and anchor dropdown; retained X/Y, explicit scope, independent safe-area correction, guide and snap preferences in Content.
- Manual positioning skips Qt font measurement; dragging still edits current cue only. Safe-area correction retains each cue's own original coordinates.
- Vertical layout counts Unicode units once per fit instead of once per candidate font size. Same geometry formula retained; actual font measurement remains pending.
- Updated two historical UI assertions to reflect removal of anchor controls; retained geometry regression tests. 186 selected tests passed; startup scope audit zero unresolved globals; compileall passed.
- Windows Qt/DPI, full regression suite and AI performance not verified. No dependency changes.
