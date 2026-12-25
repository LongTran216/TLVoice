# RC76 startup reliability
- Added native fault diagnostics, Qt logging, supervised VBS exit reporting and optional safe startup.
- No automatic deletion of preferences, models, databases or recovery files. Safe mode skips selected restore operations and requests software Qt rendering; it is not a guarantee of bypassing a native crash.
- Tests: 7 selected tests passed (including simulated import failure and native-window static checks); compileall passed.
- Windows/PySide6 unavailable here; actual crash root cause not confirmed without user logs. No runtime scheduler/ASR optimization implemented in this release. RC75 backlog remains.
