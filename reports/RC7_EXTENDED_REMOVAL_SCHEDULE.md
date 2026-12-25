# RC7 Extended Subtitle Removal Schedules (18.0.5rc8)
Base: 18.0.5rc7 Dubbing, Speaker & Workspace.

- 256 timed intervals, at most 32 consecutive ROI groups; 20,000-character filter limit to reduce Windows command-line risk. Stepped keyframe limit remains 33 points. Intervals separated by gaps remain separate; filter order is preserved.
- Balanced expression construction fixes FFmpeg parser failure observed with a flat 256-term expression. Actual FFmpeg filter smoke test passed on Linux (synthetic input, two seconds, 256 configured intervals).
- Targeted regression: 20 passed. Full regression not completed in this run. Windows GUI, real-film quality, actual models and portable offline not verified. No new dependencies. This is a narrow development upgrade, not RC7 acceptance.
