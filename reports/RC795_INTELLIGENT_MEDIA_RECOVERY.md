# RC795 – Intelligent Media Recovery

Extends RC794 persistent visual segment cache to normalized PCM chapters (multi-chapter narration only). Cache entries are keyed by source metadata, FFmpeg executable identity and normalization arguments. Each restored chapter is checked for SHA-256, frame alignment and expected duration. Copy operations check cancellation; incomplete temporary files are removed. Preview does not populate or restore persistent chapter cache.

## Verification
- Final targeted regression: 16 passed in 15.14 seconds (RC766, RC767, RC794, RC795).
- Earlier overlapping run: 10 passed in 12.42 seconds.
- Real FFmpeg cancellation test: two normalized chapters and one encoded video segment survive cancellation before mux; restart reports two audio hits and one video hit, one processing invocation, verified two-second output. Initial attempted run calls processing four times, including interrupted mux. This is not a wall-clock speed benchmark.

## Limitations
Recovery is at completed chapter/visual segment boundaries, not continuation of partial MP4 mux. Cache is best-effort, 512 MiB per cache directory, no interprocess locking. PCM can consume substantial disk space; merged PCM still requires temporary disk allocation. Source identity uses metadata, not full source digest. No Windows Qt/DPI acceptance, full-suite regression, long-duration benchmark, or new AI models. This release is source ZIP, not a standalone bundled runtime.
