# RC419 — Hybrid Semantic Intelligence

Base: RC418 plus resumed RC419 working tree. Version 18.0.6rc419.

Changes: bounded colon-led actor/action grammar; shared before_roles integration; target-scoped local AI citation validation; skip model calls with no eligible evidence. Updated legacy batch fixture to provide distinct attribution clauses for both submitted targets; prior-quote rejection and no-support/no-call tested separately.

Tests: 290 passed (RC400–419, RC300, RC301, RC303); 949 Python files AST parsed. Mock requests and loopback HTTP fixture only; no real LLM inference.

Development corpus comparison against RC418 saved outputs:
- Chí Cao Chúa Tể: 52 -> 58 named proposals (+6).
- Đô Thị Vạn Giới Chí Tôn: 224 -> 227 (+3).
- Biến Thân Tề Thiên Đại Thánh: 503 -> 523 (+20).
- Total 779 -> 808; 11,657 segment spans and texts unchanged; zero existing speaker changes. Corpus text reconstruction checked for all three. These are proposals, not gold accuracy. Cases inspected during development; no independent held-out labels.

Limitations: closed grammar, colon punctuation is not universal proof of speech, optional AI validation deliberately conservative and does not solve unsupported cases; no model integration beyond existing loopback service. Windows/DPI, full project tests, actual CPU/RAM and media tests not performed. No new dependencies. Media untouched.
