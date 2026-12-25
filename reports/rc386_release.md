# RC386 – Professional Video Workspace: session recovery

Base: RC385. This is a continuation of the workspace milestone, not the Intelligent Media Processing milestone.

## Changes
- Validate schema, paths, five-column subtitle rows, position and dialogue ID types before UI mutation.
- Atomic primary and previous valid backup snapshots, fallback when primary missing or invalid, no rotation of a corrupt primary.
- Skip writes if only saved_at changed; limit each snapshot to 32 MiB. Temporary files are cleaned after failure.
- Guard against overwriting a nonempty workspace; prevent autosave while recovery is active; invalidate subtitle caches and identify backup recovery.

## Verification
- 143 targeted tests passed, including 12 new recovery cases, timeline, preview, editor history, narrative and workspace regressions.
- 885 Python files parsed successfully.
- No new dependencies/models. No actual Windows GUI/DPI, live media playback, full test suite, model inference, measured performance, or portable acceptance. Snapshot validation is structural, not complete semantic verification of all metadata; recovery does not restore all UI settings or resume AI tasks.

## Roadmap
- Remaining Professional Video Workspace integration and live acceptance before Intelligent Media Processing; then Production Integration & Acceptance.
