# RC180 validation

Linux, Python runtime hiện tại. 33 selected tests passed (8.35s); expanded regression 368 passed (28.63s), includes earlier tests. Two Python processes, simulated decoder: one call, byte-identical WAV. Existing real FFmpeg cache test passed. Warm CTC and independent cache tests forbid PCM reads. Full suite attempted, execution timeout after >14%; no failure marker in captured partial log. Not a full suite pass. No real AI model or Windows GUI acceptance. No portable build. Backlog RC179 remains except changes explicitly listed in RC180 documentation.
