# RC268 – Dialogue Evidence Dashboard & Execution Refinement

Base: RC267. Inspector speech track now has two metric columns, an evidence coverage bar, explicit unknown state, selected region details with ordinal, aligned buttons, and an internal vertical scroll when required. The overview remains visible while inspecting a region. Single-region ASR button requires 200 ms, matching the existing recovery minimum. No automatic inference or changes to timecodes, VAD thresholds or model selection. Summary computes union durations once rather than twice. Existing RC267 stage reports retained.

Validation: see rc268_tests.log (119 selected tests passed); startup scope audit 0 unresolved globals; Python compileall. PySide6 unavailable: visual layout, DPI and real Qt startup not verified. No full suite or real AI inference benchmark. Broader AI execution optimization and speaker accuracy remain open. Screenshot numbers are presentation examples only.
