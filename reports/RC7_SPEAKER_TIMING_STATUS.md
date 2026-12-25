# Speaker & Timing Intelligence — development snapshot
Base: RC7 Speech Gate Development. Not a completed RC7 release.

- Python syntax compilation passed. Unit tests cover VAD span clipping, timing evidence, separated sample windows, row selection helpers, lock persistence and source replacement. FFmpeg decode test uses a simulated VAD and classifier.
- Real media data-path smoke test: 168 input cues, 168 output records, 254 simulated classifier calls. Full-cue mock VAD (all audio as speech); no claim of acoustic accuracy. No input media included in archive.
- Environment lacks Faster-Whisper, ONNX Runtime, PySide6 and model weights. Actual model inference, gender label accuracy, timing correction, GUI and Windows acceptance are not verified.
- Locks apply to exact unique cue and label; editing text, timecode or label invalidates its protection. Identical duplicate cues and empty labels are not locked. Retry selected/unknown only in direct Nam/Nữ mode. VAD flags are temporary tooltips and not proof that subtitle content matches spoken words. Long cues (>30 s) use bounded legacy sampling.
- Existing backlog retained; music separation, forced alignment, clustering improvements, full timeline and remaining release gates remain open.

Full regression: 423 passed, 1 skipped in 25.26 seconds.
