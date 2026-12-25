# RC1073 candidate
OCR corroboration now requires boundary-aware lexical agreement, finite OCR confidence, and the existing temporal and acoustic gates. Interval indexing is reused across suspicious ASR rows; overlapping long cues remain visible. Recovery checkpoint namespace changed to avoid replaying older waiver decisions.
Focused tests: 22 passed. No actual model or Windows GUI benchmark. RC1072 outstanding acceptance remains open. No new models or translation changes.
