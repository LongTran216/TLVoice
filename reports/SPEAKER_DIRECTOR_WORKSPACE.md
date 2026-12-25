# RC18 Speaker Director workspace
- Mode-first layout; hidden count/engine and unsupported retry/profile controls, compact buttons, count remembered. Existing collapsible section retained.
- GUI conservative assignment: second annotated speaker >=180 ms and >=20% of cue triggers review even for sequential turns. Existing API default remains unchanged for compatibility. This is a heuristic, not measured DER.
- Combined mode refuses acoustic group labels for ambiguous/conflicting turns; validates result count; stale cue guard retained in non-profile path. Labels have evidence tooltips, optional amber review, quality history, timeline refresh.
- Targeted regression: 62 passed. Python compilation passed. Qt/PySide6 and real Sherpa/voice classifier models unavailable; no actual DER or Windows DPI certification. Conservative policy may increase unknown labels. No dependencies added. Full backlog not closed.
