# RC375 – Timeline Editing Integrity

Changes: zero-delta edits preserve original timecodes; final pointer position is applied on release; lock, hidden subtitle track, changed source and changed cue data/duration cancel provisional edits. Materialize cue iterables once. No changes to model dependencies, TTS or ASR.

Verification: 61 selected pytest cases passed, including 9 new cases. GUI event handlers tested via extracted methods and mock objects, not a live Qt session. Active version check passed. Full suite, real Windows Qt/DPI, Preview/Inspector redesign, AI performance and portable runtime not verified. Source archive only. No claim of full workspace redesign.
