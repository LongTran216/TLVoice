# RC307 – Media Source Integrity Fix

Based on RC306. The user reported FFmpeg `partial file` in both audio audit and ASR extraction, with contradictory audit success. Shared bounded log inspection now rejects known incomplete/unreadable source markers even on zero exit, before AAC retry and after retry. Generic task failure guidance now directs users to replace the source for these errors. Other audit warnings no longer imply clean decoding. Existing output and source preserved. No automatic salvage of incomplete media. No additional dependencies.

Tests: 24 media tests passed including real truncated faststart MP4 and mock mixed AAC/partial warnings; 112 selected story regressions passed. AST parsed 777 Python files. Eight key modules verified byte-identical to RC306. See rc307_test_results.txt.

Limits: original user MP4 not supplied; tested synthetic truncated MP4 only. Windows GUI, actual models, full regression and Portable not verified. Global Narrative Intelligence scope previously planned for RC307 is deferred, not completed. Existing RC306 backlog remains.
