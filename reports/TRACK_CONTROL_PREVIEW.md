# Track Control & Preview Cancellation
Base: VNVoice_RC7_Smart_Model_Manager_Development.zip.
Targeted tests: 10 passed in 6.36s (Linux, real FFmpeg). See TRACK_CONTROL_TESTS.txt.
Full regression was attempted but exceeded execution limit; no full-suite pass claimed. PySide6 unavailable; Windows installer, UI, actual models and accuracy not verified.
Mute/solo applies only to Mixer Pro audition/export, not original preview playback. No realtime mixer. Inspector remains partial. Active cancellation tested at engine level, not Qt event level. Existing installation behavior retained.
