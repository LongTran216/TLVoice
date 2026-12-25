# RC1072 — Consolidated candidate
Base: Story Context Recovery. Retains previous RC1072 changes. Adds visible unresolved-before/after and context recovery counters to review summary; guards repeated context-overflow fallback attempts. No new models or translation engines.
Validation: original RC1072 focused suite 54 passed; post-change targeted suite 17 passed (overlapping tests, not additive). Expanded verification timed out; Windows/PySide6 and real model benchmarks not performed. Not a production acceptance or portable runtime bundle.
Remaining: adaptive strategy/early stop, cross-chapter accuracy, large-table performance and Windows DPI acceptance. Do not interpret AI agreement as accuracy.
