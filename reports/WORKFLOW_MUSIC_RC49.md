# RC49 – Music Arrangement & Production Preview

- New jobs use duration-weighted lyric allocation, preferring line boundaries and avoiding dangling section markers where possible. Long whitespace-delimited lines can be split into word groups. No latent/audio conditioning; segments still independent.
- New preview dialog shows planned start/end and lyrics. Large previews are limited to 10,000 rows, not a production duration limit.
- New jobs save arrangement.json and arrangement_version=2. Existing checkpoints without version retain legacy splitting. Resume validates duration as well as signal/digest.
- Join rejects malformed plans before touching output. Existing atomic publication remains.
- No dependency or Python target changes. Windows Qt, native model inference, full suite and actual Python 3.11 runtime not verified. Linux Python 3.13 targeted tests only; Python 3.11 grammar verified. Reference audio, remix, latent continuation and stem separation not implemented.
