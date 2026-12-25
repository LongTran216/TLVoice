# RC413 – Narrative Perspective Intelligence

- Adds bounded explicit mental lead, same-line named mental post-tag, and backward anaphoric thought-description rules; abstains on negation, hypothetical leads, conflicting explicit spoken lead and protected rows.
- Updates independent subtype before optional graph/scoring paths. Existing interaction graph excludes thought subtype. Stored subtype survives SQLite round trip; delivery hint respects subtype.
- Does not assign thought owner or alter speaker, attribution method, review, source spans, or existing terminology classifier. Legacy passes remain; no full perspective or flashback resolution. No dependencies or models added.

## Local tests
350 selected pytest tests passed, including 15 RC413 test cases. Not the full project suite. Windows GUI/DPI, model inference, and CPU/RAM on target not tested.

## Three development corpora (not independent gold)
Compared RC412 and RC413 default outputs. All 1,542,504 characters and 11,657 segments unchanged, including speaker and method. Thought subtype counts: Chí Cao Chúa Tể 0→4 (540 quoted segments); Đô Thị Vạn Giới Chí Tôn 1→1; Biến Thân Tề Thiên Đại Thánh 3→3. Four newly tagged thoughts remain unidentified. No improvement in speaker coverage. No ground truth accuracy claims. Default parse wall-clock single runs around 0.30, 0.77, 0.99 s in local environment, not a target benchmark. No corpus contents included in package.
