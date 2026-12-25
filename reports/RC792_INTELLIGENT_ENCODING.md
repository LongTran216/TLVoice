# RC792 – Intelligent Encoding Director
Target bitrate baseline, ABR and CRF fallback use the existing exact measurement cache. Same normalization, encoder arguments and measurement protocol are required. No change to quality gates or soft target semantics. Cache remains job-local and enabled for multiple optimization stages only.

Tests: 26 passed in 23.27s (RC788, RC791, RC792). Synthetic repeat target: 7 FFmpeg calls to zero, same decision; subsequent CRF comparison also zero calls. Real synthetic 45-second output: 1045720 to 951418 bytes, same as RC788. 30-second moving source: 2414738 bytes, 1 MB target refused; 10 MB target met.

Tradeoff: a cold baseline now computes SSIM even if already within budget. No demonstrated end-to-end speedup; cache benefit depends on repeated compatible measurements. Automatic retry after size overshoot, analysis deadline, persistent cycle cache, long-video and Windows GUI acceptance remain outstanding.
