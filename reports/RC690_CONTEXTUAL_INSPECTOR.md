# RC690 – Adaptive Workspace & Contextual Inspector

Base: RC689. Track selection switches Inspector to Information and hides the unrelated typography tab; explicit typography command and cue selection restore it. Same-track background refresh preserves explicitly opened typography. Missing-speech navigation uses CompactCommandBar, other track commands use Maximum horizontal size policy.

Regression: 13 passed, 1 skipped (Qt unavailable). New tests are static AST checks, not runtime GUI verification. Windows DPI, full suite, ASR/TTS benchmarks not performed. No changes to models or inference.
