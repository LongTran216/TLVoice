# Video Mixer integration development
Base: RC7 Speaker Timing Development. New opt-in Video Studio export controls; unchanged default legacy rendering. Pro mix requires original audio and narration. Music optional. Stage progress weights 40/60 are estimates, not elapsed-time prediction. Linux FFmpeg synthetic 2-second video, 1-second narration, 3-second music: real output duration checked within 250 ms and audio decoded. Pre-cancel preserves old output; source overwrite rejected. Python compileall passed. Windows Qt, actual model inference, active cancellation latency and remaining RC7 scope not accepted.
........................................................................ [ 16%]
........................................................................ [ 33%]
........................................................................ [ 50%]
........................................................................ [ 67%]
........................................................................ [ 84%]
.................................................................        [100%]
425 passed, 1 skipped in 25.83s
