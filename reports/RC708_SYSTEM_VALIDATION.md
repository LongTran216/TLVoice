# RC708 – System Validation

- Baseline RC701–707: 36 passed.
- RC708 targeted regression: 66 passed, including five new tests and FFmpeg production tests.
- Full suite collection before changes: 5,834 tests. Full execution not completed within environment time budget; no full-suite pass claimed.
- Small files (up to 1 MiB) now include SHA-256 in production signatures. Larger files retain metadata-only checking to avoid repeated large media reads. Old small-file checkpoints are invalidated; small input signatures may create a new workspace key. Existing workspaces are not deleted.
- Dependency read errors invalidate affected checkpoints. Final acceptance scans all branches and invalidates affected descendants together, retaining independent valid branches.
- Environment: Linux, Python 3.13.5, FFmpeg. Windows/Python 3.11 GUI and model inference not verified. No new dependencies or models.
