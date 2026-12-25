# RC839 – Unified Native Word Evidence

Primary recognition now shares structural native-word validation with recovery and review. Word-bound conversion, precise segmentation and Speech-First reconstruction reject malformed containers, missing token text, whitespace-only tokens, invalid timestamps or explicit invalid confidence, incomplete text and overlapping words. Missing confidence is allowed for older adapters. Primary and Speech-First segment tolerances remain 250 ms and 1 ms respectively. Invalid evidence retains the original segment; it does not establish that segment timing is correct. No additional inference or dependencies.

Eight new regression cases; 119 selected tests passed (3.30 s on Linux). Not a real speech benchmark, no Windows GUI validation, no multilingual forced alignment. Legitimate overlapping word timestamps can now cause conservative fallback. No changes to Preview/export UI.
