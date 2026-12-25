# RC273 – Vertical Subtitle Placement

Adds six vertical-only anchor choices preserving each cue X. Presets interpolate within the safe vertical range based on measured text height and scene aspect ratio; custom Y is constrained to that range. Existing manual and safe-existing modes are unchanged. Text orientation, text content and timecodes are unchanged.

Validation: 140 selected tests passed (including 5 new cases), static startup scope 0 unresolved globals. No Windows Qt runtime or full regression verified. No dependencies added.
