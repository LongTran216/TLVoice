# RC295 – Intelligent Offline Story Director (engineering preview)

## Scope
User-reported unresponsive offline long-story attribution and incorrect speaker inference are prioritized over the previously planned cross-pipeline consolidation.

- Analyze/import/restore story in existing TaskWorker queue, with cancellation checks in the parser and before/after document reading. Do not create a second inference scheduler. On failure/cancellation, re-enable the workspace; do not replace existing analysis with partial results.
- Preserve source spans and all characters. Detect quoted speech and dash lines, separate a simple terminal dash attribution, recognize explicit speech tags and addressees. Weaker immediate action/pronoun evidence is labeled for review; conflicting or ambiguous evidence is left unresolved. No offline LLM, speaker-audio inference, or new dependency.
- Case-insensitive registered names/aliases and approved past chapter speakers form project-scoped evidence. Do not promote unconfirmed guesses to name memory. Preserve confirmed exact spans when the same source/chapter is reanalyzed; in-memory confirmations take priority. Source/project edits require reanalysis before saving or rendering.
- Render at most 200 segments per page, including stable filtered indices, and use one source snapshot and shared voice selector model. No full-table row resizing. Guard against accidental bulk assignment to one speaker. The source editor still contains the complete text. SQLite save and a small amount of final UI assembly remain synchronous.
- Keep existing dubbing method and other engine modules unchanged from RC294; bump package and Portable names to RC295.

## Verification
165 selected tests passed (5.68 s), including 25 new parametrized/test cases in test_rc295_story_director.py, plus earlier story, model lease, exact evidence, audio, workspace, speaker and Portable regressions. See rc295_test_results.txt.

Direct comparison with RC294 parser on 17 designed cases: RC294 matched all expected speaker labels in 5/17 scenarios; RC295 in 17/17. Cases include correct abstention, conflicts and newly supported dash text. This is not a representative real-book accuracy evaluation.

Synthetic 235,000-character text with 10,000 dialogue spans, 20,001 total segments; lossless reconstruction verified. Three runs each, median pure parser time RC294 0.1030 s, RC295 0.0898 s in current Linux environment. Not a Windows UI or TTS benchmark. For 5,000 segments, display is bounded from 25,000 table cells to 1,000 per page (96% reduction by design).

## Remaining / limitations
- PySide6 unavailable in this environment: GUI worker/paging wiring checked statically, Windows 11 GUI responsiveness, DPI and actual Portable build not verified. Full regression suite not completed. DOCX/EPUB import cancellation is cooperative at boundaries, not guaranteed during document decoding.
- No representative labeled novel dataset supplied. Heuristic inference cannot understand arbitrary plot context or unrestricted pronoun chains. Quoted non-dialogue and dash lists may be misclassified; unclosed/nested quotation and complex multilingual punctuation remain limitations. Unregistered lowercase names can remain unresolved intentionally. Manual review is still required.
- RC290–RC294 remaining work: unified ASR/VAD/Sherpa evidence, real audio speaker accuracy, adaptive OCR sampling, VieNeu inference benchmarking, remaining workspace modularization and real model/Windows/Portable validation. RC295 does not claim these are complete.
