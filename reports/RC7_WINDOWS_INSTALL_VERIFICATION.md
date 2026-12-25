# RC7 rc21 Windows installation verification fix
Base: rc20. Windows log supplied by user: 542 passed, 50 skipped, 4 failed, 3 errors. Five failures/errors were bare FFmpeg executable lookup, one invalid ROI validation order, one concurrent atomic JSON replacement.

Changes: install.ps1 imports validated FFmpeg directory into parent process PATH and VNVOICE_FFMPEG_BIN, verifies both binaries, and tests/conftest.py initializes discovery for standalone pytest. Invalid ROI is rejected before optional OCR imports. Atomic JSON replacement is serialized within process and retries Windows error 5/32/33 up to eight attempts; this is not a cross-process transaction lock. Legacy balanced-removal integration test now mocks OCR engine setup as well as OCR output, consistent with its stated intent.

Linux targeted regression: 20 passed in 4.79s, including all seven reported failing test cases and simulated Windows sharing violation. Windows PowerShell execution, full suite, actual OCR optional runtime, DPI and portable acceptance remain unverified. Existing backlog unchanged. No new dependencies.
