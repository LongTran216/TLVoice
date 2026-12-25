# RC784 – Advanced Visual Editing

Based on RC783. Adds a resize handle and numeric global font-size control to the decoded-frame layout dialog. Size is clamped to 16–120 ASS units, based on drag distance relative to frame height. Displays effective portrait font size and estimated overflow. Position scope remains separate from global font size. Position and size changes share one validation callback before mutation. Landscape formatted text and raw portrait text are retained separately.

Verification: 82 targeted tests passed in 2.57 seconds, including seven new resize geometry tests and existing FFmpeg render tests. Python compilation passed. Qt mouse interaction and Windows DPI not verified; no live main-preview resizing, per-cue font size, or target bitrate feature. No new dependencies.
