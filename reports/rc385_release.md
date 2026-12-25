# RC385 – Professional Video Workspace: timeline navigation
Base: RC384 Narrative Attribution Integrity. Roadmap from user image: RC384 Professional Video Workspace, RC385 Intelligent Media Processing, RC386 Production Integration & Acceptance. Since RC384 is already used, this package is numbered RC385 and begins the workspace milestone. Subsequent milestones are planned, not implemented here.

## Implemented
- Optional page-follow under Timeline > Lớp / tùy chọn > Theo dõi vị trí phát. Default off to preserve manual editing. Updates viewport only when playhead leaves it; suspended while dragging individual or grouped cues.
- Đến vị trí phát command, zoom percentage, adaptive time ruler with subsecond and hour labels.
- Suppress zoom changes during provisional cue dragging; keep existing undo/redo and source timing unchanged.
- Reuse current debounced preview request pipeline; no new model, dependency or inference pass.

## Verification
- 50 selected navigation, timeline geometry/transaction and RC384 actor tests passed (14 new parameterized cases).
- 332 additional workspace, preview, VTT, speaker and TTS regression cases passed.
- Python source syntax validation and ZIP CRC verification performed during packaging.
- No live GUI/DPI verification: PySide6 absent from build environment. No Windows runtime or actual playback/model inference benchmark; no full suite or portable runtime acceptance. This is a scoped source candidate, not completion of entire Professional Video Workspace milestone.

## Remaining milestones
- Workspace: actual Windows GUI/DPI, preview controls, timeline interaction/scroll tests and inspector integration acceptance.
- Intelligent Media Processing: profile actual ASR/OCR and media workloads, avoid redundant decode/inference, validate cache invalidation, cancellation and media quality.
- Production Integration & Acceptance: end-to-end Windows 11 CPU-only tests, real media comparisons, release gates and portable offline packaging.

Syntax: 883 Python files parsed successfully.
