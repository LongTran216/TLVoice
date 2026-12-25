# RC442 — Scene Perspective and Presence Evidence

Base: RC441. Prioritize reported narrative attribution defect over planned music recognition work.

## Changes
- Add bounded text-derived scene perspective: named wake/solitude/cognitive anchors, pronoun continuations, observed subjects, separate mentions, explicit movement and scene reset, uncertainty vetoes.
- Use backward wake evidence for short interjections and forward local cognitive evidence for first-person monologue / location questions; suggested only. Never use an inferred speaker as a positive identity anchor. Preserve confirmed roles, conflicts, and text offsets. Keep thought/spoken classification separate (no automatic thought subtype from first person alone).
- Optional `perspective_observer` returns per-turn snapshots of focus, observed actors, mention-only entities, uncertainty and new proposal. Observed actors are textual evidence, not a complete list of people physically present. UI review label and tooltip explain perspective proposals; no new scene inspector yet.

## Verification
- `PYTHONPATH=src:. pytest -q tests/test_rc4*.py`: 432 passed (5.44s), including 11 new cases.
- Reconstructed screenshot text (the screenshot truncates part of a narration line; reconstructed completion is not original full source): all three quotes assigned as Tô Vân suggestions with and without supplied names. Mention-only Y Lam distinguished in observer. Tests cover other actors, scene change, pronoun switch, hypothetical text, explicit solitude and manual role preservation.
- Three previously supplied story sources, no supplied name list, default parse: 231991 / 526205 / 784308 characters; 1081 / 3429 / 7147 segments; 540 / 1714 / 3573 dialogue-group rows. Identified counts RC441 -> RC442: 71 -> 71, 274 -> 274, 561 -> 561 (includes system/effect). Zero changed dialogue tuples (offsets, speaker, method, subtype); original text preserved. Not an accuracy evaluation; no independent gold labels.
- Single-run parse times RC441 0.342/0.660/1.185 sec; RC442 0.410/1.053/1.513 sec, Linux development environment, not a stable performance benchmark. New pass adds overhead and needs optimization.

## Limits
Bounded rule-based state, not full semantic NLU; unknown scenes and complex multi-person dialogues still unresolved. No new dependencies/models, no media changes, music recognition postponed. No Windows/Qt GUI/model inference or full-suite acceptance. Snapshot API is diagnostic, not a user-facing scene inspector. No guarantee of attribution accuracy or exhaustive presence detection.
