# RC7 Windows installation hotfix

- Validate existing uv.lock before locked sync; refresh stale lock without --upgrade. Offline mode retains UV_OFFLINE.
- Replace UV_NATIVE_TLS with UV_SYSTEM_CERTS.
- Explicit UTF-8 reads in 18 test files and UTF-8 mode in batch launchers.
- Existing version unchanged to avoid unnecessary lock metadata changes.
- 17 targeted tests passed on Linux Python 3.13; Windows PowerShell, actual dependency resolution and model inference not tested here.
- Source ZIP does not ship uv.lock; installer creates or refreshes it locally.
