# RC779 – Portrait Preview Repair

- Composer: remove restrictive maximum button height, wrap long form rows, move frame layout action into preview region, retain scrollable configuration.
- Both workspaces: choose export dimensions within the decoded-frame layout dialog, then synchronize export controls on Apply.
- Dubbing: direct 9:16 preview action; selected horizontal caption can be positioned with a pointer in output frame. Save through existing committed position edit for current cue only, with selection and lock guards. Preview uses export safe-area projection; coordinates remain in existing 1920x1080 storage system.
- No background render or added dependency. Existing source playback remains unchanged. Static caption approximation does not reproduce libass text layout or effects exactly. Vertical-column captions are not editable here. Existing portrait safety constraints remain enabled. Target-size bitrate feature deferred.
- 56 tests passed in 13.06 seconds (RC773–777 and RC779 tests). Python compile passed. PySide6 absent; actual Qt interaction, Windows DPI and clipping not verified.
