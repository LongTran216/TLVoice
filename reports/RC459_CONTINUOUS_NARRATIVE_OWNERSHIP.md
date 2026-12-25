# RC459 – Continuous Narrative Ownership

## Scope
Extend the existing continuity provider with a bounded speech-episode pass. It uses independent named introductory and retrospective speech evidence from source text, not previous predictions as anchors. Interior quotes must have topic-pair overlap with an adjacent quote or an explicit elaboration marker. Reject questions, obvious response markers, incompatible assignments, vocatives to the owner, special content and scene boundaries. At most 32 quotes / 6000 quote characters per candidate; skip oversized episodes entirely. Preserve manual, confirmed, conflict and imported rows. Existing solitude/thought continuity remains unchanged. Also classify combined explicit bell/system notifications before attribution and expose a Vietnamese evidence description. No new dependencies or models.

## Verification
- `PYTHONPATH=src:. pytest -q tests/test_rc4*.py`: 589 passed (5.13 s), including 16 RC459 tests.
- AST parse: 1003 Python files.
- Four source corpora: 2,179,689 characters / 17,606 segments. Exact concatenation equals original input; same offsets and kinds as recorded RC458 comparison. Counts of dialogue rows with assigned speaker (includes special content): 71→71, 274→274, 564→565, 942→942. One new suggestion: Khương Thắng Nam, source offsets 245036–245228 in Biến Thân Tề Thiên Đại Thánh. No prior assigned identity changed. RC458 recorded output compared with current RC459 execution; not a paired timing benchmark.
- RC459 single-run corpus times: 0.484, 0.998, 1.607, 1.562 seconds (total 4.651 seconds). Timing is not controlled Windows performance evidence.

## Limits
Two anchors plus lexical continuity are not proof of speaker identity; a different speaker can intervene without explicit tags. This is a suggested attribution, not confirmed. Coverage improvement is small. No independently labeled gold set, no full suite, no Windows GUI/DPI/CPU-RAM acceptance, no end-to-end media validation. Unified presence memory, generalized content classification and multi-speaker reasoning remain open. No story corpus bundled.
