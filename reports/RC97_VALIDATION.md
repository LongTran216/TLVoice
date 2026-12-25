# RC97 – Professional Video Workspace

Base: VNVoice_18_Unified_Dialogue_RC96_Source.zip
Base SHA-256: 51f899946518c66df600afe639dbb1692a9724ed4b1407ddb0f6b9f81981ac3f
Version: 18.0.6rc97

## Implemented
- Native Qt splitter: preview on the left and cue Inspector on the right; reflows vertically based on main-window width (1080/1180 logical-pixel hysteresis). Independent panel disclosures persisted through QSettings, with Safe Start bypass. Optional subtitle browser below preview, hidden by default. Original table instance remains authoritative and retains IDs, selection, editing and batch controls.
- Moved add/delete/export/ASS/audit/alignment controls to Inspector, with collapsible position controls. Toolbar shortcuts to existing recognition/translation, font, audio and export settings; no duplicate processing pipelines. Search by accent-insensitive content or #row, wraps without filtering/reordering. Timeline inspector action opens Inspector when hidden.
- Original-interval audition in modal dialog using existing CueAudition with temporary QMediaPlayer and stop on close; requires a valid current video. Review roles opens existing dialog with selected row. No new inference or audio extraction pipeline.
- Optional fifth timeline track 'Vai theo câu' uses existing cue times and assigned speaker labels. Stable cached colors (can collide); unknown labels neutral. Clicking a role block selects the cue, does not independently edit timing. Hidden by default; hiding this track removes its row height. Not independent VAD/Sherpa turns or a speech separation track.
- VERIFY_GUI extended to check hidden-by-default browser, toggle and ID preservation, Inspector selection with table hidden, track toggle and render; GUI checks unexecuted locally.
- Updated user guide, changelog and portable naming. No mandatory dependency change. All RC96 speech, translation, dubbing and export modules retained.

## Validation
- Full Python suite after UI/runtime changes: 1539 passed, 6 skipped, 0 failed in 62.71s. 12 new cases (search, layout threshold, color, static wiring). Earlier intermediate full run: 1527 passed, 6 skipped.
- After README/changelog/user guide/portable naming updates: selected regression 34 passed, 1 skipped, 0 failed in 0.82s. Full suite not repeated after those final documentation/portable naming edits.
- Python 3.11 grammar and ZIP integrity checked. No real Qt runtime: PySide6 unavailable in this Linux container. No Windows DPI, real playback, model inference or actual portable build verified. Use VERIFY_GUI.bat on Windows, then manual resizing and real media tests.

## Remaining scope
Cue Inspector is not yet a fully adaptive Video/Audio/TTS-object inspector. Table remains the underlying source; true independent speech-region track, source/translation split editor, persistent per-UUID AI checkpoint, per-cue TTS regeneration, and complete canonical data migration remain outstanding. No claims of improved ASR CER, real GUI performance or portable readiness. RC98 should retain these items plus actual benchmark, CPU/RAM tuning, Batch/API and portable acceptance.
