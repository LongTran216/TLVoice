# RC773 – Portrait Video Workspace

Shared aspect-preserving contain/cover framing for composer and dubbing. Composer exposes existing portrait sizes and fit in basic options; existing 20-second output preview uses selected frame. Dubbing adds original or portrait 720x1280/1080x1920, fit, bounded 20-second output preview with subtitle/audio snapshot, manual and automatic export, Mixer Pro. ASS portrait uses a 608x1080 logical canvas and normalized horizontal positions. Output dimensions verified before publishing. Legacy default production checkpoint settings preserved.

Tests: see rc773_composer.log and rc773_reg.log. Synthetic FFmpeg tests cover actual portrait frames, fit, audio, preview length and subtitles. No Windows Qt/DPI or full regression, real long-form benchmark, face tracking, live crop preview, or visual subtitle quality certification.
