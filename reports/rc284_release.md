# RC284 – Natural Dialogue Preflight
- New quick text-only dubbing review: estimated Vietnamese syllables at 4/s, punctuation pause heuristic, selected base speed, adjacent cue slots, bounded RC283 reflow simulation. Lists original row, estimated duration, available slot, speed and suggested syllable budget. No model call, no edits, no blocking based on estimates. Final slot assumes subtitle end, not verified media duration.
- Natural-mode generation confirmation warns about estimated high-risk rows before TTS. Measured TTS review and actual RC283 1.30x cap remain authoritative.
- Estimates are not voice-specific and not calibrated; mixed languages, numbers, punctuation and engine dynamics can differ. No semantic rewriting, new prosody algorithm or font metrics in this release.
- 61 selected tests passed, compileall and startup scope audit passed. No Windows Qt or real VieNeu inference; no full suite. No new dependencies.
