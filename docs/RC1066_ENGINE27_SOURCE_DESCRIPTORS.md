# RC1066 – Narrative Engine 2.7: Source Descriptor Ownership (candidate)

## Changes
- Reuse the finite source-ownership parser with an alternate grammatical head for literal unnamed descriptors. Keep named parser defaults and legacy graph grammar intact. Use only direct source clauses; abstain on competing tags, nested/negated speech, plural subjects and ambiguous actor/object patterns.
- After existing offline resolution, suggest local per-anchor provisional identities for pending unknowns. Where the existing bounded identity graph supplies exactly one explicit naming path, suggest that real name. Preserve manual/confirmed roles and conflicts. Distinct anchors remain distinct; this is NOT a unified persistent identity for all occurrences of a character.
- Narrative AI receives the additional exact-source descriptor witnesses and can still review provisional roles. Identity authorization accepts provisional targets as well as unknown targets; remote name evidence cannot replace direct ownership evidence. Bump checkpoint policy to prevent stale prompt reuse.
- Add a separate provisional filter and count in the long-story review workspace. Provisional labels are not counted as names in the new benchmark.

## Offline evidence
Original source 637,185 characters, 5,949 segments, 2,596 speech/thought rows. Engine 2.6: 923 named, 0 provisional, 1,673 unknown. Engine 2.7: 924 named, 12 provisional, 1,660 unknown. No existing role changed; original source and boundaries preserved. One newly named proposal: La Lâm, supported by a direct unnamed speech clause and later explicit author introduction. 26-label reference remains 17 matches; 89-label reference increases 55 to 56, three unresolved reference rows now have provisional labels. Assistant-authored references informed development and are not independent evaluation.

Two alternating offline runs: medians 3.839s vs 4.147s (about +8% on this Linux environment only). 661 targeted tests passed, including 23 additional tests. Empty-provider integration completed 2,596 targets in 272 groups / 544 calls; all 12 provisional targets supplied with descriptor hints, six have identity authorization candidates. No actual Qwen inference, Windows GUI, peak RAM or audiobook evaluation. Not production release, not evidence of substantial named-speaker accuracy gains. No new model required.

## Verification
`VERIFY_RC1066.bat`

`BENCHMARK_RC1066_ENGINE27.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine26_Source_Registry_Candidate.zip"`

Benchmark records real offline comparisons, exact quotes and explicit name paths, and separates named/provisional/unknown. The packaged report additionally contains the separate mock integration run.
