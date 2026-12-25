# RC395 – Dialogue Context & Processing Integration

## Implemented
- Bounded named postposed speech predicates on the next physical line or same line, using shared character discovery facts. Blank paragraphs, negation, reaction-only tags, and introductions ending with a colon are excluded. Conflicting suggestions become pending; confirmed/manual labels are untouched.
- Merge adjacent residual audio windows before minimum-length filtering. Existing cues remain excluded.
- No new dependencies/models. No user source material or attribution exports included in release.

## Validation
- 163 selected tests passed, including 11 new tests (explicit tags, refusal of unsupported inference, manual protection, conflict, adjacent windows).
- Test.zip SHA-256 matches export metadata; Word source matches ignoring whitespace. Export contains 1714 dialogue-kind rows: 1539 pending and 175 suggested, including 40 effects, no manually confirmed dialogue rows. Automatic and saved speaker distributions match.
- Re-run RC394 baseline and RC395 on 526205 characters: 3429 total segments both; 135 -> 151 named/non-effect suggestions, 1539 -> 1523 unknown, 40 effects unchanged. 17 unknown resolved and one conflicting prior suggestion demoted. On previous corpus (784308 characters): 408 -> 413 named/non-effect suggestions, 3141 -> 3136 unknown, 24 effects unchanged; 7147 segments both. Source reconstructed exactly by parser assertion.
- These are coverage measurements, not accuracy metrics. No independently labeled full ground truth. No full suite, Windows/DPI, real ASR inference or end-to-end CPU/RAM benchmark. Multi-turn dialogue and relationship inference remain incomplete. Source release only.
