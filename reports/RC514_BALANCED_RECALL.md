# RC514 — Balanced independent recognition scheduling
Base RC513. Scope: selective independent confirmation in subtitle recognition coverage recovery, not manual packed gap recovery or primary Whisper decoding.

RC513 prioritized all actionable Whisper views before discovery windows. Under limited optional verification capacity this could starve windows with no Whisper text. RC514 interleaves two actionable windows and one discovery window, preserving source order within each category. The first slot remains actionable when possible. Unused capacity is available to either category. The existing region/seconds ledger and actual inference limits are unchanged. Deep mode retains source order. Invalid and stale candidates are still excluded; independent-only text still requires verified timecodes before insertion. New report fields count selected discovery and confirmation windows, not completed inference.

Synthetic comparison: 8 confirmation windows and 4 discovery windows, each one second, with six available independent slots. RC513 selects 6 confirmation / 0 discovery; RC514 selects 4 confirmation / 2 discovery. This is a scheduling tradeoff, not an accuracy improvement measurement. If only one or two calls remain, discovery may still be deferred; long windows can also exceed the audio budget. No model changes or new dependencies. Real speech quality, Windows GUI, RAM and whole-suite acceptance remain unverified.

5 new tests; 21 targeted tests and 1130 expanded regression tests passed on Linux. See RC514_TESTS.txt.
