# RC159 validation

101 passed in 7.17s (selected regression suite, Linux). Includes RC155–RC159, casting, timing, batch, production and dialogue fingerprint tests. Real FFmpeg with synthesized test waveform substituted for VieNeu inference: single voice A,A, cast B,C, then single voice cache reuse without synthesis; original speakers unchanged, output 48000 samples at 24 kHz. No actual voice model or Windows GUI acceptance. No new dependency. Full test suite not run.

........................................................................ [ 71%]
.............................                                            [100%]
101 passed in 7.17s
