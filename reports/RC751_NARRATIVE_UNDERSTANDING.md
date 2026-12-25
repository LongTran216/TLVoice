# RC751 – Narrative Understanding
Base: RC750. Version 18.0.6rc751.

The existing RC740 quote masking is now used before scene snapshot resets, local actor focus, post-turn anchors and legacy narrative memory evidence. Quoted scene markers cannot reset active participants in the snapshot; actual scene markers still reset. Masking is local to evidence extraction and never modifies source rows. No new model or dependency. Conservative masking can suppress ambiguous evidence. No change to speaker inference thresholds or other engines.

Validation: 24 targeted tests passed; expanded story-related regression (files importing vnvoice.story_ or vnvoice.character_director) 999 passed in 19.56s, including seven new parameterized cases. Tests cover five quote styles, real reset, focus, post-turn tag and source preservation. No actual novel accuracy benchmark, Windows Qt or AI inference test, or complete project regression. Source candidate only.
