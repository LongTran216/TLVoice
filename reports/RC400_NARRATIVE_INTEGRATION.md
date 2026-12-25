# RC400 – Comprehensive Narrative Integration

## Implemented scope
- Independent bounded retrospective speech ownership (Nói đến đây / Nói xong), explicit named voice descriptions, same-line named voice bridges, and explicit named subject/action introductions. Do not infer from alternating speaker order. Do not use newly inferred labels as anchors. Keep manual/confirmed/imported/conflict rows protected; conflicting independent evidence becomes pending. Added Vietnamese evidence labels for review.
- Share one task-local text-only CharacterIndex across the four independent evidence passes. No new dependency, model, network call, or persistent global cache. Other legacy inference passes remain intact.
- Exact-silence boundary selection now uses prefix counts of nonzero samples instead of rescanning each 80ms candidate window. Candidate order, target coverage and 25-second cap remain unchanged. Extra temporary array bounded by the existing search window; this is not a measured whole-task speed improvement.

## Corpus replay (without supplied known-name hints)
| Corpus | Characters | Rows | Dialogue-kind rows | Named suggestions RC399 -> RC400 | Unknown RC399 -> RC400 | Effects | Exact reconstruction |
|---|---:|---:|---:|---:|---:|---:|---|
| Do Thi Van Gioi Chi Ton |526205|3429|1714|193 -> 212|1481 -> 1462|40|yes|
| Bien Than Te Thien Dai Thanh |784308|7147|3573|421 -> 485|3128 -> 3064|24|yes|

19 and 64 added suggestions respectively; coverage, not measured precision or recall. The new rules remain suggestions and may misattribute ambiguous dialogue. Full scene memory, unrestricted coreference, semantic understanding and consolidated scoring across all legacy passes are not complete. No gold annotations. No user story or project data distributed.

## Verification
485 selected narrative and media regression tests passed, including 29 new RC400 tests. 909 Python files parsed successfully. Tests include deterministic PCM boundary equivalence, explicit evidence, conflict/manual/imported protections, no speculative recipient and same-line voice bridge, shared index reuse, evidence labels and source preservation. See RC400_TESTS.txt. Full suite not run. Linux environment has no PySide6 or faster-whisper installed: no Windows 11/DPI, real model inference, GUI or portable offline acceptance. No measured end-to-end CPU/RAM or ASR quality gains. Existing models/dependencies remain unchanged.
