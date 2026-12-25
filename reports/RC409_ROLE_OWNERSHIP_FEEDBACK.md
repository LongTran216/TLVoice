# RC409 – Role Ownership & Feedback Validation

Shared directional clause parser now recognizes explicit title/name apposition, named speaker apposition, voice ownership in postposed tags, and bounded facial expression + vocal manner introductions. Both attribution and interaction graph consume the same evidence. No additional default inference pass or model.

Feedback validation helper accepts only explicitly confirmed manual dialogue labels with matching SHA256, valid non-overlapping offsets, and no conflicting labels. It is not yet wired to GUI/import or training. The supplied new export (RC406) has zero confirmed dialogue labels; its automatic suggestions are not ground truth. The Word and export text match ignoring whitespace.

Corpus comparison (RC408 -> RC409):
- Chí Cao Chúa Tể: 231991 characters, 1081 segments, 39 -> 46 named, 501 -> 494 unknown.
- Đô Thị Vạn Giới Chí Tôn: 526205 characters, 3429 segments, 223 -> 223 named.
- Biến Thân Tề Thiên Đại Thánh: 784308 characters, 7147 segments, 503 -> 503 named.
All text reconstructed exactly; no prior assignments changed. Development corpora, not independent accuracy evaluation. No private corpus bundled.

287 selected regression tests passed, including 10 new cases. No full suite, Windows GUI, real ASR or RAM acceptance. Anonymous identities, pronouns in ambiguous scenes, thought classification, sequence reasoning and robust semantic parsing remain unresolved. Existing media unchanged. No new dependency or model.
