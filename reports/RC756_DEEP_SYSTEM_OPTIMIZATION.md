# RC756 – Deep System Optimization

Base: RC755. Scope: concurrent source digest deduplication in decoded PCM workflows, not all system bottlenecks.

- Existing SHA-256 LRU remains 64 entries. A fixed pool of 64 striped locks coordinates requests in the same process by normalized resolved path; no unbounded lock registry. Metadata and change token are checked after acquiring the lock and again after hashing or a cache hit. Cancellation is checked before, during timed lock acquisition, and before returning cached evidence. Locks release on exceptions.
- Unsupported change tokens still require hashing each time. Such requests may serialize; unrelated paths can collide on a stripe. No cross-process deduplication is claimed. No changes to ASR/TTS models or inference policies.
- Four new test cases cover shared hashing, cancellation/error recovery, missing change token, and mutation during concurrent hashing. Targeted regression including RC199 and RC745–756: 122 passed in 4.99 s. See rc756_regression.log.
- Direct comparison on one generated 64 MiB file, four concurrent requests synchronized at entry, Linux, actual SHA-256 read: RC755 4 hashes (256 MiB logical reads), RC756 1 hash (64 MiB logical reads), same SHA-256. One elapsed measurement: 0.1130 s vs 0.0662 s. OS page cache and scheduling affect timings; logical reads are not physical disk traffic. See rc756_digest_benchmark.log. No claim about end-to-end AI throughput.
- Remaining: full regression on final RC755/RC756, Windows 11/Python 3.11 NTFS and Qt/DPI testing, real model inference benchmark, portable offline runtime. Source ZIP only.
