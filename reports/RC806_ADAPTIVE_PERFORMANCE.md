# RC806 – Adaptive Performance Intelligence

Scope: composer I/O and storage reliability. Not a global CPU/RAM/ASR/Preview redesign.

- SHA-256 is accumulated during cache copying instead of rereading the complete destination. Store and restore each avoid one full logical read (N bytes for an N-byte payload; 2N to N logical read bytes, not a measured disk throughput claim). Existing checksum format and cache keys remain compatible. Mux hardlink checkpoint still uses independent digest. Cancellation, corruption rejection and separate mutable copies are retained. This is not post-write physical disk verification.
- Source metadata probes are reused within a single inspection only; source identity is checked before returning. Duplicate source entries retain their order and duration. Four references to a single file require one probe instead of four (75% fewer calls in that test case).
- Cache restoration skips insufficient free space before copying; chapter admission uses the shared disk reserve and mux rechecks after optional music crossfade allocation.
- Cache cleanup excludes hardlinked entries from estimated released bytes until the last link is removed. Logical bytes are still reported; physical allocation may differ.
- No new dependencies or models. Version 18.0.6rc806.

Validation: Python 3.13.5 / Linux / FFmpeg 7.1.5. 12 passed in 0.58s (new tests, cache manager, RC805, cancellation); overlapping 17 passed in 13.68s (new tests, RC802–805). Union: 22 distinct passing tests. The larger RC794–806 regression attempt timed out without a final result. No Windows 11/Python 3.11 Qt/DPI, actual AI-model or multi-hour media benchmark. Not a certified offline runtime bundle. Existing GUI/CPU/RAM/ASR behavior not modified in this release; broader proposed RC806 scope remains unverified/unimplemented.
