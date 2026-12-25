# RC760 – Character Intelligence / Persistent Diagnostics

Base: RC759. Adds optional `speaker_diagnostics` to existing schema 1 video session, preserving backward compatibility. Records are diagnostic reason codes only, not commands to modify labels. Save after binary classification/retry, restore after subtitle rows are loaded, clear in-memory diagnostics when resetting video. Existing atomic session and backup mechanism reused.

Validation: source metadata signature (resolved path, device, inode, size, mtime_ns), exact ordered cue hashes (text and timecode), exact labels, bounded reason strings and unique in-range integer row indices. Missing, stale or malformed diagnostics ignored. Source signature is metadata, not content hash; no guarantee against deliberate metadata-preserving modification. Any cue or label change invalidates the entire diagnostic snapshot. Old sessions without diagnostics remain usable; previously lost reasons cannot be recovered. No model or threshold changes. No embedding persistence.

Tests: 269 passed, 1 skipped in 12.59s, includes six new tests, JSON roundtrip, stale source/cues, invalid diagnostics, backup/legacy and static wiring. Python compilation passed. Linux environment; no real Qt/Windows or model inference validation, no full regression. No measured accuracy improvement claimed. Source ZIP only.
