VNVoice Studio 12.3.30 - Subtitle removal layout hotfix

Changes:
- Subtitle preview no longer stretches vertically to fill the entire splitter.
- Video frame is constrained to the original aspect ratio, available window height, and a 680px preview ceiling.
- Timeline and subtitle navigation stay directly below the video frame.
- Preview height recalculates when the workspace changes size and after a new frame is loaded.
- All existing TTS/video/subtitle modules are retained.

Validation: Python compileall passed. Qt visual runtime on Windows was not available here.

Run in PowerShell from VNVoice folder:
uv sync
uv run vnvoice
