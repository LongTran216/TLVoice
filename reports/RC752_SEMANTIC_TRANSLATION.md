# RC752 – Semantic Translation

Base: RC751. Changed translation_quality.py and added 12 regression cases.

Existing audit compares digit runs; explicit sign, percent/per-mille and colon markers can change while runs remain identical. Compare marker multisets tied to digit runs when digit multisets agree. Normalize NFKC and Unicode minus. Treat hyphens between digit runs as possible ranges; do not infer decimal/grouping conventions. Advisory only; no automatic rewriting or model invocation. Existing metadata checks remain intact. Existing autonomous and UI audit consumers receive the new warning.

79 targeted tests passed in 6.55s, including autonomous production and translation checks. No full regression, real HY-MT or Gemini inference, Windows or Qt acceptance performed. Marker heuristics can flag valid verbalization or miss complex numerical expressions; this is not semantic equivalence verification. No new dependencies or models.
