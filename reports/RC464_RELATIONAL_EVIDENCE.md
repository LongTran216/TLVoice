# RC464 – Relational Narrative Evidence

Scope: incremental candidate, not comprehensive architectural acceptance. No new model or dependency. Shared ClauseEvidence is reused by the new relational provider in existing conflict-aware fusion. It never propagates its own predicted labels as anchors. Only unknown dialogue is eligible; confirmed/external/conflicting assignments remain intact. Request/transfer requires identical object and explicit actual named recipient; addressed question/answer requires compatible imperative and named questioner's reaction; acknowledgement requires independent previous speaker plus compatible advice/question and another named actor's nod/shake. These are heuristic proposals, not calibrated probabilities.

Selected regression: `PYTHONPATH=src:. pytest -q tests/test_rc4*.py` — 640 passed in 4.87 s, including 10 new tests. Initial failures from redundant graph construction were corrected by querying only local shared evidence. One synthetic gaze-plus-question example still inherits the wrong previous speaker before fusion; not solved by this patch and not counted as a passing case. Direct-address example works. Full suite, Windows/DPI, RAM, and independent gold labels not tested.

Four-corpus comparison against saved RC463 output: 71→71, 275→275, 569→569, 946→947. Totals include system and sound-effect labels: 1861→1862. All 17606 row offsets and kinds unchanged; 2179689 source characters preserved by exact reconstruction. Only one changed row, offset 599526–599531 in Bất Bại Thăng Cấp 1, unknown→Phùng Lôi (acknowledgement followed by his nod). No other label changed. New character suggestions in that corpus 662→663 / 2660. These are coverage counts, not accuracy. New parse times 0.545,1.118,1.975,1.724 s (5.362 s combined, single run, not matched benchmark).

Outstanding: shared full scene state, content classification, systematic old-label audit, 118 candidate review, gold dataset labels, selective semantic model evaluation, global redesign. Do not treat this release as satisfying the overall proposed acceptance target.

AST syntax: 1008 Python files passed.
