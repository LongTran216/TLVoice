# RC819 – Adaptive Acoustic Decision Intelligence
Based on RC818. Chronological context calculation retains original row indices; sorted cue behavior unchanged. Evidence can now survive row reorder, while identical ambiguous fingerprints remain excluded. Review budgets include up to 350 ms context per edge; upper bound intentionally includes end padding even when actual PCM is shorter. Full review uses duration + 350 ms to avoid deferring otherwise valid nonoverlapping cues. Default 32-cue / 120-second priority cap unchanged in value, stricter in meaning. No ASR model/settings/dependencies changed. Two existing tests updated to reflect changed budget and unordered evidence behavior; four new tests added.

Synthetic scenario: 32 cues of 3.75 s spaced every 5 s, duration 160 s. RC818 selects 32, 120 s target, 142.05 s padded input; RC819 selects 27, 101.25 s target, 119.8 s padded upper bound, 5 deferred. Not a real-model speed or accuracy benchmark. No claim that total work across all sessions decreases. No full-suite/Windows/Qt/DPI validation.

Targeted test output:
........................................................................ [ 46%]
........................................................................ [ 93%]
..........                                                               [100%]
154 passed in 4.17s
