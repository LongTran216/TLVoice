# RC849 – Overlap-Aware Speech Recovery

Gap scan retains only preceding core evidence that can intersect the next core. A fully covered core skips VAD; partially covered cores still run primary VAD with full context, then alternate recovery operates on the union of primary and prior evidence. Evidence is reset per free range. No negative VAD result is cached. Progress and PCM read accounting are unchanged. `covered_core_skips` counts fully covered cores. No ASR cache format or model changes.

Synthetic gate test: a 15.25 s source with complete first-window evidence requires one rather than two primary VAD calls; coverage remains 244000 samples. Partial prior evidence does not prevent discovery of uncovered speech. This is not a measured real-model speedup. Reusing positive evidence assumes VAD coverage is sufficiently reliable; it is not proof of lexical completeness. Windows GUI, multilingual forced alignment, actual speech benchmark and full suite remain unverified.
