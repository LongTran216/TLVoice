# RC793 – Budget-aware Encoding

A baseline encode already within the target video sample bitrate needs no SSIM comparison because it is kept unchanged. RC793 skips that measurement and allows a size-only cache entry (score null). Such entries never satisfy full-quality requests or tighter budgets; cadence measurement disallows the shortcut. All quality gates for altered encodes remain unchanged.

Real FFmpeg synthetic 640x360 15 FPS sample: 3 -> 2 FFmpeg calls for a generous target, identical decision. 30s motion test: 2,414,738 bytes for both 1 MB (quality protected, target exceeded) and 10 MB (met). 45s fallback test: 1,045,720 -> 951,418 bytes, SSIM 0.997193, target 1 MB met.

Final targeted tests: see rc793_regression.log. Additional overlapping logic tests: rc793_logic.log (prior to last extra test). No full-system, Windows Qt, or hours-long benchmark. No automatic re-encode, persistent cycle cache, checkpoint or PCM optimization implemented. No new dependencies. This is a narrowly scoped release candidate.
