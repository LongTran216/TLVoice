# RC805 – Production Resource Intelligence

Adds a 16 MiB disk reserve before composition and during FFmpeg polling, and a pre-mux estimate (cycle bytes per second + nominal audio bitrate, 10% margin). Estimate is not a hard upper bound and does not reserve disk space. Completed workspaces are marked only after a valid checkpoint is published or recovered; the existing cache manager can explicitly clean these workspaces with nonblocking owner locks and known-name/redirect checks. Unmarked workspaces and unexpected files are preserved. Hard-linked files are not counted as freed bytes by workspace cleanup; other cache groups still report logical bytes. No automatic orphan deletion or analysis deadline. Linux tests only; Windows Qt and NTFS not verified.

Regression: 21 passed in 8.79s, including 3 new tests. Synthetic FFmpeg sources, not multi-hour media. No new dependencies.
