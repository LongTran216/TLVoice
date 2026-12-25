# RC731 – Adaptive Voice Intelligence

Base: RC730. Changed shared adaptive narration planning, not the TTS model. At an exact character cap, a whitespace match ending beyond the cap was ignored even when the preceding word fit. This could create a tiny extra fragment. Adaptive mode now uses whitespace start offsets; the two-chunk tail check accounts for stripped whitespace. Existing semantic-only behavior is unchanged. Adaptive policy v4 prevents incorrect reuse of older chapter plans; existing per-content cache can be reused where enabled and compatible. Old test policy assertion updated, not removed.

## Evidence
- 149 targeted regression tests passed (3.14 s), including 8 new parameterized cases.
- Direct comparison of RC730 and RC731 on 401 constructed inputs, caps 100–900 in steps of 2: 1203 vs 802 planned chunks. Seven-run median planner time 98.34 vs 97.02 ms on this environment. This is a deliberately adversarial synthetic workload, not a representative corpus or TTS inference measurement.
- No new dependency or model. No measured change in voice naturalness. No Windows/real-model/full-suite acceptance. Source ZIP, not bundled runtime.
