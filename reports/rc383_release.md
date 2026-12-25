# RC383 – Narrative Actor Switch Guard
Base: RC382. No new models or dependencies.

- Final offline attribution veto for explicit unnamed actor switches before a quotation, e.g. “người kia”, “một người khác”, “đối phương”. Prevents earlier context suggestions from inheriting a preceding named actor. It marks the role unresolved/conflict, not a new identity.
- Bounded 500-character preceding narration check. Preserves source spans, text, confirmed/manual roles, structural labels and imported assignments. Does not infer gender or resolve arbitrary pronouns. Conservative matching can increase unresolved rows; no claim of general semantic understanding.
- 190 selected tests passed in 4.34 seconds, including 14 new parameterized cases. Full pytest, real novel accuracy benchmark, Windows GUI/DPI, real model inference and portable offline acceptance not run. TTS/ASR and RC282 dubbing modules unchanged.
THU MUC MA NGUON: /tmp/rc383/VNVoice
PHIEN BAN MA NGUON: 18.0.6rc383
VNVOICE DANG IMPORT: /tmp/rc383/VNVoice/src/vnvoice/__init__.py
PHIEN BAN DANG CHAY: 18.0.6rc383
KET QUA: DUNG MA NGUON VA PHIEN BAN

AST checked: 881 Python files.
