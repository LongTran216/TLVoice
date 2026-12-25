# RC452 – Contextual Role Ranking
Reuses existing heuristic ranking for explicit identity introduction + possessive speech subject, and named bodily affect + independent subsequent action. No new dependency. Rejects ambiguity, competing named subjects, scene breaks, and selected nonactual predicates. Previous suggestions protected by existing late-provider fusion. This is not general semantic parsing or calibrated confidence.

509 tests passed (tests/test_rc4*.py), including 9 new parameterized cases. Four-story comparison using identical text and parse_story: all 17,610 segments and 2,179,689 characters preserved; see summary below. No Windows/GUI/model/full-suite/independent gold validation.

- 231991 chars: 71 -> 71; 0.508 -> 0.47 s (single run); changes: [].

- 526205 chars: 274 -> 274; 1.079 -> 1.145 s (single run); changes: [].

- 784308 chars: 561 -> 561; 1.684 -> 1.738 s (single run); changes: [].

- 637185 chars: 926 -> 928; 1.496 -> 1.383 s (single run); changes: [(8824, 'Chưa xác định', 'Mã Thống'), (20199, 'Chưa xác định', 'La Thiên')].
