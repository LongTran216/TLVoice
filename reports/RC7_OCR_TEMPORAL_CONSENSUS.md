# RC7 rc16 — OCR Temporal Consensus

Source: rc15. User-provided original video 1920x1080, duration 892.667937 s, H.264 + AAC, no text subtitle track. Supplied ASS: 9019 events, median duration 80 ms, 8872 durations <200 ms. 86 events start before 8 s. Exact normalized matching in rc15 creates a new event on each OCR spelling difference. This is independent of the prior batch recovery fixes.

Changes: conservative fuzzy comparison of long Han lines, frequency-based selection of an observed spelling (confidence tie break), short low-confidence noise bridging bounded by similar Han observations, guard for sustained high-confidence text changes and digits, Chinese-only isolated Latin noise suppression near Han evidence, review flags for merged variants. Potential risk: genuine similar consecutive cues can merge if confidence is low; source samples remain in checkpoint for review. No perfect recognition claim. Optional white glyph/black outline filter is only suitable for that visual style; preview and timing use the same transform. Filter mode is included in checkpoint identity. The GUI refuses automatic replacement of existing cues if >=20 results and >50% shorter than 200 ms; report/SRT retained. This is a heuristic, not a universal validity rule.

Actual supplied video first 8 s (re-encoded local sample, Linux Tesseract system chi_sim, ROI x=.18 y=.84 w=.64 h=.09, 4 FPS, filter on, no refinement): 32 sampled frames, 4 output cues, 2.671 s wall time in one run. Results:
- 0–2750 ms: 我和谢氏太子和区有过一段校园恋情
- 2750–5250 ms: 他骄稍难驯脾气坏
- 5500–7000 ms: 却唯独对我服软
- 7000–8000 ms: 百依百顺

The first line should read 我和谢氏太子爷有过一段校园恋情; errors remain. The 250 ms gap is unresolved. This comparison uses different OCR settings, not a controlled performance or CER benchmark. No full-video output claimed. 31 targeted tests passed (temporal consensus, extraction, timing, throughput, batch). Full regression, native Windows GUI, real RapidOCR, other engines and clean offline portable not tested in this turn. No model or dependency changes. All previous backlog retained.
