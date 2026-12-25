# RC431 – Dependency impact and pip cache

- Added reverse transitive dependency impact simulation for multiple selected packages. Includes conservative inactive extras, cycles, unknown packages, warnings and protected packages. Not uninstall authorization.
- Added selectable dependency table and impact dialog, pip cache info and explicit `PURGE PIP` confirmation. Uses current interpreter, no shell, checks process exit status. If pip is not installed (possible in uv environments), reports failure; no automatic installation or fallback.
- No new dependencies. uv/Xet cleanup, uninstall and content deduplication remain unimplemented. Story and media logic unchanged; no new corpus benchmark.
- 377 RC400+ tests passed (4 new). Actual pip purge verified against isolated temporary cache, never the user's cache. All Python files parsed. GUI source integration only; Windows/PySide6 and NTFS not tested. Cache purge affects shared download cache and may require future online downloads. 
