# RC1072 Context Recovery
Balanced mode expands contiguous context only when an empty local ownership scope can be recovered. Limits: existing character budget, 32 rows per direction, no scene marker crossing. No verifier changes. Overflow fallback disables recovery. Synthetic tests only; real model and Windows GUI not verified.
