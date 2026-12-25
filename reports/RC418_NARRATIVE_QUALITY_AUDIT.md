# RC418 – Narrative Quality Audit

Scope: repair explicit speech omissions (buột miệng, nói giọng quái gở, fronted passive gaze and location), explicit named backward thought ownership, reject external imports as independent predictions in feedback evaluation, provide read-only offset-level audit CLI.

Run `python AUDIT_STORY_QUALITY.py source.txt --output audit.json` in installed environment. Optional `--labels attribution.json` uses exact source hash and confirmed manual spans. Output is create-only; includes offsets but not source text. Coverage denominator is dialogue + thought (excludes effects/system); not precision.

Validation: 247 tests in RC400–RC418 group passed. Three development corpora, 1,542,504 characters, 11,657 segments; identical spans/text and existing assignments, two new suggestions in corpus 0 (explicit passive speech and location speech). Default named assignments 50→52, 224→224, 503→503. Named backward thought rule tested synthetically, no new corpus assignment. Selected 18 named turns from first portion of corpus 0 manually interpreted by developer for diagnostic comparison: RC417 8 correct, 0 incorrect, 10 unknown; RC418 10 correct, 0 incorrect, 8 unknown. Nonrandom, development-only, not independent gold or user-confirmed; cannot generalize accuracy. No source or private annotations bundled.

Remaining: unknown/anonymous identities, implicit speech, pronoun resolution, role graph, thought vs quoted terminology, scene state, held-out gold and UI integration. No model or dependency changes. Media untouched. Windows/DPI, RAM and full project tests not performed.
