# RC414 – Scene State Intelligence

Base: RC413. No new dependencies or models.

Implemented: explicit named movement events with source spans; bounded grammatical forms for completed departure/return; rejection of negation, intent, reported and hypothetical forms; reset events applied in source order; pre-reset relationship evidence not reinserted. Integrated into opt-in relationship graph, not default attribution.

Tests: 230 passed (tests/test_rc4*.py), including 12 new cases. Three development corpora: 231991 / 526205 / 784308 characters; 1081 / 3429 / 7147 segments. Exact text and default attribution preserved against RC411 reference (RC413 default also matches reference). Opt-in changes: zero; departure snapshots: 6 / 0 / 0. These are snapshots, not six independent departures. No gold labels.

Limitations: grammar-bound, not a general scene parser; anonymous identity, pronoun movement, remote speech, full presence inference and persistent cross-chapter state unresolved. No Windows/DPI, full-suite, model or CPU/RAM acceptance. Media unchanged.
