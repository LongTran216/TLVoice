# RC206 – Adaptive Dialogue: boundary evidence
- GUI enables adaptive split review; legacy API default preserved.
- Separate single-speaker, weak single-speaker and missing evidence. These are interval-based heuristic assessments, not ground truth or identity assignments.
- Exact normalized contiguous word matching, ±250 ms capped by midpoint of neighboring gaps; multiple matches rejected. Keep text and word timing, no clipping or interpolation.
- Allow short one-Han-character parts only with duration >=300 ms and support >=0.90 (when previously rejected for length).
- Allow annotated speaker overlap <=120 ms only wholly between recognized words; per-word speaker guards unchanged. This is not acoustic overlap detection.
- Thresholds are conservative engineering choices, not calibrated.
- 89 passed, 1 skipped (selected regression, simulated ASR/diarization). User ASS inspected structurally; no model inference on MP4.
- Pending: true speaker identity mapping, adjacent-cue joint reconstruction when gaps are absent, actual speaker/ASR benchmark, unified workspace, selective CTC, unified resource recovery, Windows/Portable acceptance. No automatic role assignment.
