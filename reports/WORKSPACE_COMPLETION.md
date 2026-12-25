# Workspace completion development
Base: Visual Workspace Integration. No stable release claim.
Targeted tests: 12 passed in 8.47 seconds (test_finish_workspace, test_timed_regions, test_video_mixer). Includes actual FFmpeg region and mixer tests; subtitle snapshot test mocks render. Full regression attempted but timed out. Python compileall passed. PySide6 unavailable; no Windows or model acceptance.
Keyframe syntax: key,seconds,x,y,width,height; last key ends schedule. Step changes only, maximum 33 keys, no mixed syntax. Edited subtitles are included in pre-rendered preview if burn enabled. Geometry smoke now rejects oversized windows; this does not check all clipped controls.
