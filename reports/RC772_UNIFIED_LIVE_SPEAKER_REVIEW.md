# RC772 – Unified Live Speaker Review
Base: RC771. Version 18.0.6rc772.

## Changes
- Shared guarded casting transaction validates live source, cues, bindings and saved casting before updating any role. Batch requires valid row indexes, nonempty known label, no locked rows, and no duplicate cue lock ambiguity. Single cue review explicitly permits intentional edits to locked cues. One persistent casting write before UI refresh; syncs role table, voice bindings, timeline, session. Existing dubbed audio is not regenerated automatically.
- Duyệt vai: table (cue/time/role/confirmation/content), non-editable dropdown with separate custom role input, live save and move to next cue. Default lock protects confirmed labels. Confirmation without lock is visible in current runtime; not a new persistent confirmation schema.
- Báo cáo: table, current and batch assignment using one selector; unknown selection and visible unlocked selection are separate. Existing locked cues are excluded from manual batch and retry. Retry continues to use only selected unknown cues in gender mode, closes report to run queue. Direct audition uses one lazily created player, stops on selection, filter, save and close. Refresh report counts and reasons after commit, preserve local diagnostic policy. JSON optional audit retained.
- Remove separate Kiểm tra lại menu on main panel. Existing underlying recovery implementation retained.
- Acoustic samples table with inline identity input and known-name choices; confirmation/removal separate, launch disabled when anchor bank lacks required count or uses invalid identity labels. Block generic Nam/Nữ estimates as identity anchors. Compact actions for acoustic result, visual, AI context and combined review dialogs. No added engine or model.

## Verification
See rc772_regression.log. Targeted speaker suite, anchor recovery, casting commands, diagnostics, and new tests. Qt tests skipped in Linux environment without PySide6. Prior static expectations for removed duplicate routes and QListWidget were updated to check replacement routes/table. Earlier test run failed one obsolete route assertion; corrected and reran.

## Remaining limitations
- No real Windows 11/DPI, Qt playback or Sherpa/ONNX model benchmark in this environment. UI changes are implemented but not visually certified. Group labels retain existing internal Nam/Nữ (ước lượng) names; confirmation status distinguishes manual selection. No new accuracy claims. No full repository regression.
- Report edits via shared role selector rather than embedded dropdown in every row, to limit widget overhead. Current cue and batch save separate explicit actions. Locked cue correction remains in Duyệt vai. Unlocked confirmation survives only as runtime tooltip, default lock persists. JSON remains audit-only, not another editing route.
- Advanced visual/context/combined dialog action layouts compacted, not a complete redesign of all workflows; no actual model comparison. Acoustic review still needs at least two identities with 2–4 samples each and competitive evidence. No automated assignment from visual/context suggestions.
- No changes to compression pipeline in this release; postponed FPS/bitrate intelligence.
