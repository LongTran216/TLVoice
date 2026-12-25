# RC411 – Semantic Event Intelligence

Base: RC410. No new dependencies or models. Media, GUI and experimental identity settings unchanged.

## Changes
- `story_events.py`: bounded ordered event records (actor, predicate, target, modality, relative span); explicit subject switches, subordinate observations, simple apposition, recognized action chains; recalled targets and blocked speech separated. Thought events do not generate audible speech evidence. Unrecognized or ambiguous grammar abstains. Event spans are relative to the trimmed clause, not absolute document positions.
- `story_clause.before_roles`: uses the event analyzer as a fallback after existing exact rules. Consequently shared graph and clause attribution consume the same evidence. Existing assignments are not overwritten by clause enrichment; conflicting pre/post evidence prevents new attribution. No new recursive prediction or global alias merging.
- New tests: 19 parameterized cases, including manual protection, negative cases, explicit subject switch, and negated action vs negated speech.

## Measured comparison (default mode)
| Source | Characters | Segments | RC410 named / unknown | RC411 named / unknown |
|---|---:|---:|---:|---:|
| Chí Cao Chúa Tể | 231991 | 1081 | 46 / 494 | 50 / 490 |
| Đô Thị Vạn Giới Chí Tôn | 526205 | 3429 | 223 / 1451 | 224 / 1450 |
| Biến Thân Tề Thiên Đại Thánh | 784308 | 7147 | 503 / 3046 | 503 / 3046 |

Exact reconstruction and identical segmentation offsets verified. All five changes were unknown-to-named, inspected against local text; not an independent gold evaluation. Named includes proposed roles, not measured accuracy. Effects excluded from named/unknown. No personal story data bundled.

340 selected regression tests passed; 931 Python files compiled with zero errors. Full suite, Windows GUI/DPI, ASR/TTS inference and CPU/RAM acceptance not performed. Grammar remains rule-based and limited; no general semantic model, no full event graph or persistent character presence, no new receiver resolution, no gold dataset. RC410 unnamed identity remains experimental. Future work: scoped relationship graph, identity binding, actual scene presence, and independently annotated evaluation; avoid treating coverage as accuracy.
