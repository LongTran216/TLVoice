# Mixer controls development snapshot (not RC7 release)
- Based on RC7 Audio Mixer Development.
- Added final-output fades (0–30 seconds, capped at half duration), duration probing, FFmpeg progress polling, cancel/terminate/kill and atomic output publication. Integrated with existing task queue and Audio controls.
- Tests: 406 passed, 1 skipped on Linux, including real FFmpeg fade and pre-cancel output preservation. No Windows GUI, in-flight cancellation or actual model inference acceptance performed. Progress is approximate based on media duration; cancelled tasks currently use existing generic error UI. FFprobe may take up to 15 seconds before cancellation is observed.
- RC7 scope remains incomplete; see BACKLOG.md.
