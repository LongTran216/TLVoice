# RC6.5 HTTPS repair
- Base: RC6.5 Timed Restoration.
- Verified TLS context combines platform CA roots and certifi; optional VNVOICE_CA_BUNDLE adds a trusted PEM CA. Hostname and certificate checks remain enabled.
- Applied to Sherpa, FFmpeg and urllib-based AI API requests. uv installer uses native TLS roots.
- Regression: 396 passed, 1 skipped (Linux, Python 3.13). Certificate failure simulated; actual Windows proxy, GitHub model download and inference not verified. No claim of complete ten-group acceptance.
- Existing custom CA must be obtained from trusted administrator. Never disable TLS verification.
