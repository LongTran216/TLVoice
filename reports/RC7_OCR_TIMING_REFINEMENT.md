# RC7 – OCR Timing Refinement (development)

Optional second pass, disabled by default, samples at 24 Hz only around detected cue boundaries (one coarse step before, half a step after). Requires a monotonic transition between expected normalized texts; nonempty observations below 0.80 confidence are ambiguous. Uncertain boundaries retain original values; adjacent cues share their boundary; invalid overlap or zero duration is rejected. No new cues are discovered by this pass. Exact duplicate images reuse OCR results within each window. Hybrid keeps ASR timestamps. Progress allocates a separate refinement stage. The coarse checkpoint is retained on cancellation; the refinement stage restarts on resume.

Timing remains an estimate on a local FFmpeg sampling grid, not original-frame PTS precision. Blank recognition is not proof that text is absent. Repeated local seeking and OCR can cost additional CPU time; this is opt-in. No new dependencies. No actual Windows GUI or real-film benchmark in this environment. All previous outstanding release gates remain open.

Tests: synthetic transition and ambiguity, shared boundary, real FFmpeg decoding with injected deterministic reader, existing OCR extraction and model setup tests (including real Tesseract). See test log below.
........................................................................ [ 14%]
........................................................................ [ 28%]
........................................................................ [ 42%]
........................................................................ [ 56%]
........................................................................ [ 70%]
........................................................................ [ 84%]
........................................................................ [ 98%]
..........                                                               [100%]
514 passed, 1 skipped in 27.69s
