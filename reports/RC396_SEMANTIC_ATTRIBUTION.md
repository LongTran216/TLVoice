# RC396 – Semantic Attribution & Processing Optimization

## Implementation
- Independent bounded named subject + explicit speech predicate, including postposed tags after temporal discourse prefixes, same-subject actions, and named objects/recipients. No alternating-speaker inference or global pronoun assignment. Confirmed/manual/imported roles are protected; conflicts remain pending. This is a rule-based grammatical evidence extension, not a new semantic model.
- Deep recovery indexes sorted disjoint targets for wordless ASR rows. Rows carrying word timing use the previous exhaustive validation; thresholds and decode budget unchanged.

## Verification
- 349 selected regression tests passed, including 21 new RC396 cases. Test logs in RC396_TESTS.txt.
- Synthetic grouped recovery: 4 wordless rows × 3 windows formerly 12 projections; now 3 projections, identical accepted outputs and one decode call. No end-to-end performance claim.
- Real corpus replay: Test.zip source 526205 characters, 3429 segments, 166 non-effect named suggestions, 1508 unknown, 40 effects (RC395 reported 151/1523/40). Prior SQLite longest chapter 784308 characters, 7147 segments, 421 non-effect named suggestions, 3128 unknown, 24 effects (RC395 reported 413/3136/24). Source reconstruction exact in both. These are coverage statistics, not verified speaker accuracy.
- No extra dependencies or models, no personal source text, database or export in release.
- No full test suite, Windows/PySide6/DPI, real ASR inference or end-to-end CPU/RAM validation. Narrative coverage remains low; multi-turn identity and semantic reasoning incomplete. No manually confirmed gold corpus. Source release only.
