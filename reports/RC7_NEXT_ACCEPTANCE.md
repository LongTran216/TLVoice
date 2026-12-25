# RC7 rc14 — quality and runtime hardening
Base: 18.0.5rc13 Integrated Acceptance. No dependency changes.
- LiveMix guards reentrant callbacks and forces paused seeks, but no Qt/Windows playback verification; no realtime mastering.
- ROI proposals combine nearby horizontally aligned text lines and reject nonfinite confidence. Still sampled Tesseract, not continuous tracking.
- DER with shared speaker labels, overlap included, zero collar, no automatic permutation; no actual model benchmark.
- API voice registration/TTS share GUI execution admission, return HTTP 409 when busy. CLI and preview remain outside.
- DPI matrix requires actual valid nonempty smoke reports, not just process exit code. Physical Windows DPI unverified.
- Portable checks reject empty required files and handle tool execution errors. Candidate archive explicitly named; no binary/model bundle or clean Windows test.
- Targeted regression: 9 passed. Full regression timed out after 87%+ without reported failure in partial log; no completion claim.
- All previous backlog retained. Not Stable; no Windows/AI inference acceptance.
