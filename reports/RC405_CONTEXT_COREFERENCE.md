# RC405 – Character Coreference Intelligence

Changes: reject grammatical operator prefixes in automatically discovered names (not user supplied names); experimental independent subject/pronoun evidence, pre/post direction, bounded focus and possessive chain, competing-name and scene veto. Observer API `coreference_observer`, opt-in `coreference_experiment`; no GUI toggle. No new dependencies. Media unchanged.

Actual corpus benchmark, default RC404 -> RC405: Đô Thị Vạn Giới Chí Tôn 223 -> 221 assigned, 1451 -> 1453 unknown, 40 effects, 3429 segments; two false identity labels “Nhưng Tiêu Động Trần” removed (not corrected to an individual). Biến Thân Tề Thiên Đại Thánh 496 -> 496 assigned, 3053 unknown, 24 effects, 7147 segments. Exact text preserved. Opt-in adds one proposed Tiêu Động Trần line “Trúc Cơ trung kỳ.” on first corpus, zero on second. No gold corpus; coverage is not accuracy. No claim of global coreference, gender resolution or role acceptance. The prefix rejection is conservative and could remove valid unusual names from automatic discovery; known names can still be supplied.

Tests: 230 passed across character director and selected RC393–405 suites, including 15 new parameterized cases. Windows 11 GUI/DPI, real ASR/TTS, full suite and CPU/RAM performance not verified. Keep those as open acceptance gates. User data excluded from release.
