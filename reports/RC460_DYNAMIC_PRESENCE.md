# RC460 – Dynamic Character Presence

Continuity provider now maintains a conservative local roster, established only by explicit solitude, updated by existing movement_events. A visitor entering suspends solitary attribution; explicit departure can restore it for the remaining person, including a different person from the original owner. Unparsed narration, unknown entrants, inconsistent departures, unanchored multi-person turns, scene boundaries and conflicts invalidate closure. Simple named mental references and neutral actions by known participants preserve closure. This is not a general presence detector or a guarantee that the scene is closed. No models/dependencies added. Existing confirmed assignments preserved by the existing attribution guard.

## Verification
- `PYTHONPATH=src:. pytest -q tests/test_rc4*.py`: 602 passed in 5.60 s (13 new cases).
- AST parse: 1004 Python files.
- Four corpora: 2,179,689 characters, 17,606 segments, reconstructed text exactly matches each original. Serialized tuples (start,end,kind,speaker,method) equal saved RC459 results for all four corpora. Assigned dialogue counts including special content: 71, 274, 565, 942; total 1852. No new proposals.
- Single-run timings: 0.481, 1.176, 1.787, 1.483 s (4.927 s total); RC459 recorded 4.651 s, not a controlled paired benchmark.

## Limits
Only a local closure assumption from explicit solitude and tightly recognized movement, not omniscient world state. Unknown speech or unparsed text can invalidate it; off-scene speakers and implied events may be missed. No independent labeled corpus, full suite, Windows/DPI, RAM or media end-to-end acceptance. No corpus bundled. General content classification, unified presence memory across providers, dialogue reasoning and accuracy targets remain open.
