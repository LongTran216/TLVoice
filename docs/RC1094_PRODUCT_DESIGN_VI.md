# RC1094 — Product / UX / Architecture Design

## PO/BA
- Narration remains the canonical duration axis.
- Each slideshow scene has one image reference and one positive duration.
- Scene ordering and duration edits must produce a contiguous timeline.
- Audio mismatch is visible and requires explicit confirmation before saving.
- Invalid manifests must never replace the last valid manifest.

## UX
- Entry point remains the existing Timeline action in Ghép video & audio.
- A compact table shows scene, start, end and editable duration.
- Up/down controls reorder scenes; following timecodes are recalculated immediately.
- Header summary reports total duration, audio delta, aspect warnings and duplicate groups.
- Save/Cancel are explicit; no additional workspace tab is introduced.

## Architecture
- UI delegates validation to `load_slideshow_manifest`.
- `analyze_slideshow_visuals` uses bounded streaming SHA-256 reads and existing cached FFprobe dimension probing.
- Manifest is written to a sibling temporary file, reloaded/validated, then atomically replaced with `os.replace`.
- Original relative image references are preserved when saving.

## QA edge cases
- Duplicate filenames in different folders: path identity is carried in Qt item data, not inferred from display names.
- Reorder with different durations: both scene path and duration move together.
- Short duration / transition conflict: manifest validation rejects invalid values.
- Audio mismatch: user must explicitly confirm saving an out-of-sync draft.
- Failed validation/write: temporary file is removed and existing manifest remains untouched.
