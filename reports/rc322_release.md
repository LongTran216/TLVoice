# RC322 – Intelligent Execution & Quality (source candidate)

Baseline: RC321 source ZIP. No new dependency or model. Changes limited to story sequence attribution and shared idle retention policy, plus version metadata and tests. Existing inference and dubbing implementations unchanged.

## Implemented
- Conservative addressed dialogue solver: explicit vocative at beginning of question, immediately following reply marker, independently verified same-speaker tags at both sides, no intervening narrative or scene boundary. Never use new assignments as anchors. Preserve confirmed roles, source offsets and all content. New qualitative evidence label. This is a bounded three-turn rule, not a general global solver.
- Shared model idle lease: reject non-finite, boolean or inconsistent RAM telemetry before extending retention. Normal retention policy unchanged; no change to native inference parameters.

## Verification
- 277 selected regression tests passed in 10.75 seconds (RC295–322, TTS memory and idle policy). 15 new parameterized cases. AST parse of 805 Python files. Full pytest not run.
- Real corpus Bất Bại Thăng Cấp 1, application input 637185 characters: 5953 segments, 2630 dialogue, 32 thought, 193 system, 91 effect, 32 info, 2975 narration. 587 human dialogue/thought assigned; 22.05% coverage; no new vocative rule matches. Input to TTS matches source after whitespace normalization. Single parse 0.575 seconds, not an end-to-end benchmark. No evidence of improved corpus accuracy or coverage.
- Source candidate only. Native VieNeu/Whisper/Sherpa inference, Windows GUI/DPI, full regression, portable offline and gold-label benchmark pending. No actual RAM reduction benchmark. Do not mark broader roadmap completed: unified narrative solver, dynamic resource orchestration, OCR moving backgrounds, audio speaker precision, actual TTS speed, Inspector, media quality, music all remain open.
