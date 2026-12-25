# RC173 validation

Environment: Linux, Python, FFmpeg, fake TTS for audiobook tests. Database initialized using vnvoice.db.init_db. No real VieNeu/Sherpa/Whisper inference or Windows GUI acceptance.

- Targeted document suite RC162–169 and RC173: 62 passed in 2.90s (includes 8 new test cases).
- Selected regression RC130–173 plus pipeline integrity, pipeline v3 and text tools: 332 passed in 16.75s. Suites overlap; do not sum.
- A preliminary run before DB initialization had 1 failure in legacy worker replay test (missing voices table); initialized DB and reran successfully. No test disabled or removed.
- New tests: deterministic adaptive segmentation, Inspector/checkpoint identity, single-pass copy and digest, cancellation, avoiding staged digest pass, rolling ETA, restart with unchanged edit/reference and rejection of changed edit/reference.
- Actual TTS speed, audio quality, peak RAM on Windows 11 CPU-only 16GB remain unmeasured. Full test suite and Portable Offline remain unaccepted.
