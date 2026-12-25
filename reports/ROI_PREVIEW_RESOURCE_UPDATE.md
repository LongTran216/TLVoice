# 18.0.6rc11 — ROI and preview resource update
Base: 18.0.6rc10 source ZIP.
- ROI proposals: compact adjacent overlapping spatial boxes only when union area <= 125% of either input. Preserve gaps and original detected extent. Raw checkpoint rows validated individually. The existing render limit of 128 filter runs remains; highly variable schedules may still require splitting. Review before render because the union can cover extra background.
- Live preview: linear fade envelope from media clock, same half-duration clamp as offline mixing. Qt timer quantization (200 ms) remains; no live LUFS, limiter or sidechain ducking. Offline mastering unchanged.
- Timeline FFmpeg preview: apply shared CPU budget capped at two decoder/filter threads (not a global concurrency cap).
- No dependency changes.
Tests: 41 passed on Linux; see ROI_PREVIEW_RESOURCE_TESTS.txt. Real FFmpeg synthetic clips and mock algorithms, not real model inference. No full regression, Qt/Windows DPI, clean portable acceptance. All remaining backlog stays open.
