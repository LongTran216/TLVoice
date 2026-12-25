# RC408 – Narrative Intelligence Integration

Implemented a bounded, shared clause analyzer in `story_clause.py`. It uses existing exact role grammar, supports explicit subject/action/speech chains, and distinguishes a completed postposed speech predicate from a forward colon-introduction. Only previously unknown rows receive suggestions; protected, conflicting and pre-existing assignments are unchanged. A name mentioned in quoted speech does not establish a speaker. Gesture-only responses do not count as explicit speech. The interaction graph and scene snapshots now use the same directional clause evidence, with explicit disagreement represented as conflict. This is still a closed grammar, not a general semantic parser. Existing scoring, sequence and coreference experiments remain opt-in. Media tasks unchanged.

Corpus comparison (same source.txt from Test.zip and chapters.content from the supplied SQLite database; inputs are excluded from release):

| Corpus | RC407 named | RC408 named | RC407 unknown | RC408 unknown | Qualified scoring diagnostics before/after |
|---|---:|---:|---:|---:|---:|
| Do Thi Van Gioi Chi Ton | 221 | 223 | 1453 | 1451 | 29 / 82 |
| Bien Than Te Thien Dai Thanh | 496 | 503 | 3053 | 3046 | 84 / 139 |

All 3,429 and 7,147 output spans identical across versions; all source characters preserved (526,205 and 784,308). Only 2 and 7 existing unknown rows changed to suggested named roles. The nine changed contexts were reviewed against adjacent narration during development; this is not an independent gold benchmark or a measurement of global accuracy. Qualified diagnostic counts include existing assignments and must not be interpreted as new assignments or validated confidence. Corpus was used for development; no held-out evaluation. The constrained grammar is still coverage-limited, including a bounded non-speech-negation pattern. No new dependencies or models.

Tests: 405 selected regression tests passed, including 15 new parameterized cases; AST parse 925 Python files. No Windows 11/DPI, live ASR/model inference, full application performance or full test suite acceptance. No claim of production readiness. See RC408_TESTS.txt.
