# RC272 – Smart Subtitle Position & Preview Engine

Base: RC271 (18.0.6rc271). Version: 18.0.6rc272.

## Changes
- Dragging the active, selected subtitle in Preview explicitly overrides the bulk position scope to `current`. The selected bulk scope is preserved for later deliberate Apply operations.
- New anchor `safe_existing` moves each selected cue's existing center into its estimated safe area independently, using formatted lines, font metrics, effect padding, user margin and 12% scale headroom. Oversized captions are centered on the affected axis; this does not shrink text or guarantee fit.
- Preview no longer silently clamps stored center coordinates on redraw; explicit drag bounds use transformed item geometry. This aligns the anchor intent with ASS rather than silently moving imported edge-positioned cues. Manual edge positions may visibly clip; use safe correction explicitly. Exact Qt/libass pixel parity and motion translation safe margins are not certified.
- Reject non-finite normalized geometry. No changes to cue text/timecodes or AI models. No new dependencies.

## Verification
- 171 selected tests passed (see rc272_tests.log), including 8 new parametrized cases, existing FFmpeg/libass motion/surface and startup checks. Initial new test harness lacked package context; corrected and reran.
- Startup scope audit: 0 unresolved globals (static only). Python compileall passed.
- PySide6 unavailable in this environment. No real Windows GUI/DPI/drag or frame parity acceptance, no full regression suite, no FPS benchmark. The safe-area calculation is a font-metric approximation; long text and motion translation can still exceed bounds.
- Remaining: actual Windows 11 acceptance, complete mixer redesign, runtime resource orchestration, AI model accuracy, full regression.
