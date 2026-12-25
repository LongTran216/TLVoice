# RC1066 Revision M — Focal Identity & Dialogue Run Planning

Development checkpoint based on L. No new models or changes to Qwen runtime profiles.

- Reuse the existing semantic-frame parser for finite descriptor-headed speech predicates. A named object of a gaze/gesture does not become the speaker. Anonymous candidates remain target-local, not globally merged, and need the two independent AI passes. No name is invented. The new path keeps the old explicit-tag and conflicting-owner checks.
- Recover a bounded run of quoted self-reflections only with matching independent narrative witnesses before and after. No propagation from predicted speakers, no blank-paragraph crossing, competing subject or addressee; do not change the utterance subtype or locked roles. A possible monologue is still a suggestion; no inference of solitude or universal same-speaker rule.
- Scene planning treats a short contiguous run as a scheduling unit (not a single speaker). Preserve each eligible target once, source offsets, scene limits, context and target caps. Split long runs if needed. Policy v12 invalidates previous AI reply cache keys. No change to inference model or RAM configuration.

## Independent original L ZIP vs M benchmark

637,185 source characters, 5,949 spans, 2,660 ordinary speech/thought segments. Exact source and offsets preserved. Offline unknown 1,865 -> 1,862; three added suggestions, zero withdrawals and zero named-to-named changes. The 89 assistant reference labels are unverified: 49 -> 52 match; 40 -> 37 unknown. One L regression remains relative to K (La Lam). The group planning benchmark covers 2,379 targets; 560 contiguous ordinary quote runs. At 8K, groups 251 -> 254, split runs 45 -> 2; at 4K, groups 675 -> 725, split runs 164 -> 23. These are character-budget scheduling measures, not actual tokenizer or model timing. A fake provider returning source-derived anonymous hints yielded 2 -> 4 accepted provisional proposals. They are not named-identity accuracy or model performance. No real Qwen inference, peak RAM, Windows GUI, independent gold accuracy or complete Portable Offline acceptance. 446 selected tests passed.

Run VERIFY_RC1066.bat and BENCHMARK_RC1066_FOCAL_IDENTITY.bat source.txt revision_L.zip. The benchmark report contains source quotations: keep it local if private. Keep 8K default; 4K incurs additional groups. Existing reference is tied to the specific supplied novel, not a general-purpose label set. Do not treat this checkpoint as complete.
