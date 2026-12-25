# RC7 Advanced Region & Timeline — 18.0.5rc9

Base: VNVoice_RC7_Extended_Removal_Schedule_Source.zip (18.0.5rc8).

## Implementation
- 2,048 timed intervals, 128 consecutive ROI groups, 240,000-character internal graph safety bound. Scheduled rendering and PNG preview use a temporary FFmpeg filter script rather than embedding the expression in the process arguments. File is removed on completion/failure. Exact gaps remain intact for normal schedules; manual interpolation intentionally covers the interval between two start markers.
- Removal workspace: select a region followed by another region, press “Nội suy vùng tới mốc kế”, specify step >= 0.1 seconds. Coordinates and dimensions interpolate in discrete steps. This is manual motion approximation, not automatic tracking. Preview and output retain the FFmpeg delogo approximation; hidden details cannot be reconstructed exactly. Up to 127 intermediate rows per interpolation, with overall limits checked before modifying list.
- Playback no longer silently changes table selection while the editor retains another cue. Active [start,end) captions use their stored position; drag on a different active cue cannot mutate the selected cue. Timeline edits reject lock, invalid interval and no-op. No new dependencies.

## Validation
- Final complete pytest run: 562 passed, 1 skipped, 32.61 seconds on Linux Python 3.13.5. See RC7_ADVANCED_REGION_TIMELINE_PYTEST.txt.
- Synthetic FFmpeg 7.1.5 export and preview with 2,048 intervals and graph exceeding 32,767 characters exercised by tests. This is not a Windows command invocation or real-film benchmark.
- Compileall passed. PySide6 unavailable in this environment; GUI logic tested through extracted methods and mock objects, not actual interactive Qt.

## Release status
Development source ZIP, not RC7 final. Still requires automatic OCR ROI tracking, true realtime mixer, full professional inspector, model-based ASR/speaker benchmarks, restoration quality validation, complete unified runtime and resource management, locked Windows dependencies, actual Windows GUI/DPI and model inference, and clean offline portable acceptance. See docs/BACKLOG.md and docs/RC7_CUMULATIVE_ROADMAP.md. No claim of completing entire scope.
