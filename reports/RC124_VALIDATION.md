# RC124 – Deep Recall Review
- Forward empty Whisper windows and windows without valid candidates to installed independent recognizer.
- Record independent transcript and checked status in existing unresolved coverage report; never insert unverified timestamps or discard existing captions.
- Index unresolved windows for linear lookup.
- Two new tests with mocked engines; see RC124_TEST_RESULTS.txt.
- Limitations: no AI source separation, stereo recovery, or independent timestamp alignment; no actual model inference or Windows GUI/full regression. Additional decoding of silent regions can increase CPU time. Existing report format is extended, not a new review GUI.
