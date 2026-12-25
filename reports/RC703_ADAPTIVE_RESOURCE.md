# RC703 – Adaptive Resource Intelligence

Scope: automatic dialogue recovery target scheduling, not a new ASR engine.
- When the target budget is constrained, reserve one short boundary candidate (<=700 ms, within 350 ms of a real cue), at most 20% of target budget, when independent candidates also exist. Geometry is advisory, not speech confidence.
- Keep longest-first ordering for remaining work; preserve 12 target / 45 s per batch and 2 batches per session. Existing decoder limits and RC702 evidence rules unchanged.
- Avoid creating a residual 1–99 ms solely due to target budget clipping. Example 1050 ms target / 1000 ms budget: schedule 950 then 100 ms instead of 1000 then lose 50 ms below the planner threshold.
- Display target seconds versus target budget in automatic recovery status. Actual decoder context and runtime differ.
- Update old RC649 mocked UI fixture with RC702 checkpoint context and resume control (no production bypass).

Validation: 22 passed in focused scheduler/checkpoint suite; 135 passed, 3 skipped in RC670–703 regression suite (overlap). 200 deterministic randomized budget invariant cases included. No actual model inference, Windows GUI/DPI or end-to-end speed/WER benchmark performed. No new dependency/model. Source ZIP only.
