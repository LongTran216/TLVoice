# RC865 – Dual Boundary Timing Integrity

RC864 used native word boundaries in place of segment boundaries when available. Identical word evidence could hide contradictory internal cue boundaries. RC865 compares both kinds independently at corresponding normalized text positions. Segment-only inputs retain the previous fallback comparison. Invalid or overlapping rows, empty lexical evidence and invalid tolerances are rejected. NFC normalization makes composed and decomposed Vietnamese comparable. No timestamps are manufactured and no additional inference is scheduled.

Synthetic regression: identical words and a 600 ms conflicting internal segment boundary are rejected. A conflicting native word boundary is also rejected even when segment boundaries match. Canonically equivalent Vietnamese strings match. Seven new cases; 303 selected tests pass.

Limitations: 350 ms tolerance unchanged; not a forced alignment model; may reject legitimate differences in segmentation or word evidence. No actual ASR, Windows UI, memory or throughput benchmark. Existing preview/export unchanged. No additional dependencies or model required. Source ZIP only.
