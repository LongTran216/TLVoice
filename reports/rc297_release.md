# RC297 – Deep Contextual Character Intelligence

Implemented: bounded second-pass dialogue reasoning; addressed question/reply with explicit questioner on both sides, explicit continuation pronoun with a first-pass speaker anchor. Inferences remain suggested and never seed further inferences. Conflicts untouched. Blank-line scene breaks and intervening narrative reject these rules. Progress and cancellation extended to third phase. UI labels distinguish the two new methods. Source spans unchanged; no dependency added. Version and portable naming updated.

Scope limits: heuristic rules, not a language model; may misattribute dialogue even when conditions match. No full scene graph, general coreference, calibrated confidence, or full character profile implementation. Previous manual labels are retained after analysis as before. No full-suite or Windows GUI/model/portable validation. Pending RC290–296 items remain open. Six protected modules byte-identical to RC296: subtitle_dubbing, autonomous, production_emotion, engine, subtitle_ai, tts_idle. Main UI changed only for labels.

Tests: 116 passed (selected RC290–297, story and portable regression group). Python source syntax checked. ZIP CRC checked separately at packaging.
