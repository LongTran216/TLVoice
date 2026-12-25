# RC298 – Narrative Cognitive Engine

Implemented bounded same-subject narrative chains (named anchor, one to three intervening pronoun action clauses, matching pronoun speech tag). Only closed action vocabulary; no inference across newline or truncated 180-character window. Suggested labels only; no new inferred dialogue anchors. Alias lookup now canonicalizes case variants and rejects conflicting case variants; manually registered titles supported. UI label for narrative chain. Version and portable names updated. No new dependencies.

125 selected tests passed, including 7 new cases. Source AST parsed; six protected modules byte-identical to RC297. Earlier RC295–297 tests retained. Full scene graph, unrestricted coreference, calibrated confidence, project-wide semantic profiles and LLM not implemented. No full suite, real model, Windows GUI or actual portable build validation. RC290–297 remaining items stay open. No measured end-to-end speedup or corpus-level accuracy claim.
