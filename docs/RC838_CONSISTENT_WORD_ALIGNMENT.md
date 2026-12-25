# RC838 – Consistent Word Alignment Evidence

Fix three alignment/evidence modules to reject overlapping word intervals. The simple alignment helper also rejects ambiguous repeated text and gaps over 650 ms. Valid contiguous words retain their original timestamps. Changes affect proposals/evidence, not automatic recognition timing itself. No new model or dependency; no multilingual forced alignment or real-speech benchmark. Strict rejection can increase manual review. Preview/export unchanged. 88 selected tests passed, including five new cases.
