# RC233 – Adaptive Audio Intelligence

Base: RC232. No new dependencies or changes to AI inference settings.

- Separate voice reference signature from checkpoint signature: corrupt cache can be regenerated for custom voices without false source-change errors.
- Edge-only scanning for exact digital padding; interior PCM preserved, bounded block reads, strict copy length checks. The renderer still validates decoded clips before and after trimming.
- Propagate cancellation from clause-cache validation instead of swallowing InterruptedError as OSError.
- Reject incomplete overflow-tail reads instead of certifying silence.
- Update version and portable naming.

Verification: 101 selected tests passed in 6.38 s, Linux Python 3.13.5, FFmpeg available. New tests compare PCM exactly, exercise corrupt-cache recovery with mocked TTS, and reject incomplete tail reads. No native VieNeu inference, full suite, Windows GUI/DPI or Portable Offline acceptance; no end-to-end speed or accuracy benchmark. Remaining work: adaptive model lifecycle across engines, unified cache management, progress prediction, deeper audio naturalness and timing improvements, Windows acceptance. RC234 workspace optimization remains next.
