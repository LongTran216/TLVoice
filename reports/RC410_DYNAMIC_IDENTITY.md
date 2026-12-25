# RC410 – Dynamic Character Identity (experimental)

Adds optional `dynamic_identity_experiment` and `dynamic_identity_observer` to `parse_story`. Direct unnamed speaker tags are detected with bounded grammar and directional evidence. Each occurrence is isolated using source offset; no global alias merging, no automatic linkage across occurrences or chapters. Existing assignments (including manual/imported/conflict) are not modified. Default off, no UI switch. No new dependencies. Media unchanged.

Benchmark on supplied sources: 231991 chars / 3 new provisional labels; 526205 chars / 1; 784308 chars / 0. Exact source reconstruction verified for experimental runs. These are proposals, not verified accuracy. The three labels in the first book may refer to the same character; intentionally not merged. Need scoped identity resolution and chapter-qualified persistent IDs before production activation. No gold benchmark, Windows UI or actual ASR/TTS tests.

166 selected regression tests passed (RC400–409, RC410, character director). 
