> Lịch sử trước RC67: các hướng dẫn dịch offline trong tài liệu này đã hết hiệu lực.

# RC44 visual workspace update
Unified audio workspace and three additional QSS finishes implemented. Native Windows Qt/DPI verification pending. Vocal/stem separation (previously proposed RC44), multitrack timeline, remix/song extension, long-song inference, mastering acceptance and portable offline remain open. All earlier backlog retained.

# RC39 stability update
Timeline timer lifetime and native smoke sizing revised. Windows/PySide6 teardown and geometry acceptance pending. ACE-Step CPU dependency audit added; validated inference-only profile, installer, model acquisition, compatibility and real 15/30s inference remain open. All earlier backlog retained.

# RC37 visual update
Five QSS finishes implemented; actual Windows visual/DPI validation, true shadows and timed animation still open. ACE-Step CPU feasibility benchmark prepared but no model inference executed. Music engine integration remains gated by real results. All prior backlog retained.

# RC35 geometry update
Shell perimeter and recognition/tasks width policy revised; native window border behavior, actual Qt geometry and all prior release gates remain open.

# RC33 appearance update
Shared palette integrated; Windows live theme, geometry, DPI and custom-painted timeline visual acceptance remain pending. Existing functional backlog unchanged.

# Backlog
All partial/pending rows in REQUIREMENTS_MATRIX.md remain open. Priority: actual media waveform/thumbnail generation, timeline integration and Qt/Windows validation, inspector redesign, removal workspace, then other tabs. Follow MASTER_ROADMAP.md; do not mark complete based solely on Python unit tests.

RC6.2: finish dubbed waveform, track controls, inspector, all-tab responsive QA, persistent preview cache and active extraction cancellation. Validate Windows installer, FFmpeg checksum endpoint, external OCR tools and real model inference.

RC6.3: remaining inspector, all-tab responsive redesign, zoom-dependent fresh thumbnail sampling, active extraction cancellation, persistent cache, track mute/hide, mixer, external OCR installers and all prior core/AI requirements remain open.

RC6.4: viewport thumbnail sampling and rounded clips implemented; verify Windows interaction and latency. Active extraction cancellation, waveform resolution, inspector, mixer and all earlier pending requirements remain open.

RC6.5: verify outer page scroll on Windows at multiple DPI and window sizes; measure toggle latency. Original waveform viewport detail implemented; narration viewport detail, inspector, mixer, track controls, cancellation and all prior pending core/AI requirements remain open.

RC7 development snapshot: narration viewport waveform and preview extraction safeguards added; GUI acceptance and remaining RC7 requirements stay open. See reports/PREVIEW_UPGRADE_STATUS.md.

Audio Mixer development snapshot: standalone WAV mixer and Audio UI added, with actual FFmpeg tests. Video timeline mixer integration, live audition, fade controls, cancellation, two-pass loudness verification, Windows GUI acceptance and all remaining RC7 scope are still open.

Mixer controls snapshot: output fades, FFmpeg timestamp progress and cooperative cancellation implemented; cancellation before publish preserves existing output. Still open: active-cancellation integration test on Windows, video timeline integration, live audition, two-pass loudness verification, GUI acceptance and all other RC7 requirements.

### Voice Classifier development — remaining release gates
- Direct cue ONNX and combined Sherpa + cue ONNX are implemented; actual ONNX weights/inference, accuracy labels and Windows GUI remain unverified.
- Energy gating is not speech VAD or background separation. Need genuine VAD, music suppression, speaker-aware alignment, manual lock/reanalysis UI, confidence calibration and adaptive clustering. Existing speaker-only optional acoustic profile still uses legacy F0.
- Retain all preceding RC7 obligations; not a complete RC7 release.

### Speech Gate development
- Integrated Faster-Whisper bundled Silero VAD adapter before production cue classification, with no silent fallback. Speech span clipping and deduplication tested with injected detector. Installer now smoke-checks VAD. Actual VAD and classifier inference remain unverified in this environment (faster-whisper and classifier weights unavailable).
- Added stale cue/label guard at first diarization completion; later legacy pitch stage and manual locks still need work.
- Music separation, timecode correction, all other existing release gates remain open. No RC7 release acceptance.

### Speaker & Timing Intelligence development
- Added per-cue VAD timing evidence (up to 30 seconds), continuous speech-window sampling, selective direct ONNX retry, persistent exact-cue label locks, and late-stage stale-result guard. Longer cues still use legacy bounded sampling and are flagged. Timing flags are diagnostic only, not forced alignment or verified text alignment.
- Remaining: actual Silero/ECAPA/Sherpa inference and accuracy measurement on labeled media; background music suppression; speaker-aware text/timecode alignment; adaptive clustering; Qt/Windows usability including lock and retry controls; all prior RC7 requirements and release gates. No RC7 release acceptance.

### Video Mixer integration development
- Added opt-in Mixer Pro to Video export with original/narration/music, independent gains, ducking, normalization and limiter. Render uses a single mixed audio stream, staged MP4, duration guard and cancellation checks. Tested real synthetic media with music longer than video and pre-cancel/source protection.
- Remaining: timeline live audition/track controls, two-pass loudness, active render cancellation responsiveness, silent source support, GUI and real Windows validation, ASR alignment, background separation, adaptive Sherpa clustering, Visual Restoration and all prior open requirements. Not RC7 acceptance.

### Audio Mastering development
- Implemented two-pass loudnorm measurement/application with float PCM staging, finite-stat handling for silence, bounded cancellable FFmpeg passes, ducking background padding and silent-video source support. Synthetic audio LUFS and silent-video integration tests pass.
- Live audition, timeline/inspector, GUI validation, actual model inference, timecode alignment, background separation, adaptive clustering, visual restoration and all previous outstanding release gates remain open. Not RC7 acceptance. Two-pass processing requires additional temporary disk space; stage progress is not continuous for normalization passes.

### Timeline & Mixer Audition development
- Added opt-in offline audition in Audio and Video workspaces through existing task queue, sharing the same mastering path as Video export. Temporary WAV is presented in a modal transport dialog; it is not a realtime mixer, and video audition represents the full mix before final video-duration limiting/encoding. Gain changes require regeneration.
- Timeline track menu toggles visual representation only (not playback/export mute or solo); selected cue summary shows row, duration and role. Existing editing and history retained. Full professional inspector, track mute/solo, synchronized video/audio live playback, active cancellation and persistent cache remain open.
- Regression 429 passed, 1 skipped on Linux; actual FFmpeg silent-video audition test passed. PySide6 unavailable; Qt/Windows UI and real AI inference not verified. All previous unresolved roadmap items remain open; no RC7 release acceptance.

### Smart Install & Preview Cache development
- Added bounded local runtime discovery, scan-only inventory, Python reuse, opt-in offline installer and persistent viewport thumbnail/audio and overview audio caches. See reports/SMART_INSTALL_PREVIEW_CACHE.md.
- Still open: Windows PowerShell/installer acceptance, actual downloads and checksums, full regression completion, OCR runtime/language validation and automated setup, full overview thumbnail persistence, active extraction cancellation, professional Inspector and mute/solo, synchronized realtime audition, all existing AI/timecode/restoration/runtime/workspace release gates. No RC7 release acceptance.

### Smart Model Preparation development
- Default installer now attempts default model preparation with local reuse and separate smoke status report; overview thumbnail persistence added.
- Pending: actual Windows installer execution, real weights and inference, offline VieNeu SDK contract, repair of damaged Whisper without valid local copy, Qt font deployment validation, full regression, all previously open RC7 gates. No release acceptance.

### Track Control & Preview Cancellation development
- Mixer Pro Video export and offline audition share non-destructive mute/solo gain resolution (mute takes precedence; multiple solos allowed). Controls are in Video export options, not realtime playback. Timeline selected-cue summary now includes endpoints and a shortcut to existing text editor; full Inspector remains open.
- Preview workers receive cooperative cancellation tokens; FFmpeg child is killed when superseded by a different source or viewport. Targeted tests exercised actual active FFmpeg cancellation and muted output. Windows GUI/lifecycle acceptance remains open.
- Smart Model Manager retained unchanged. Full regression completion, Qt font fix, model inference/accuracy, all earlier release gates remain open. Not RC7 acceptance.

### Precision Cue Alignment development
- Added opt-in existing original-language subtitle alignment using offline Whisper word timestamps, exact normalized text matches (including Chinese), bounded search, ambiguity and overlap guards, locked-cue protection, source/cue snapshot checks and explicit confirmation. Existing cue text and labels are unchanged; undo is per row. This is not forced alignment and does not guarantee acoustic accuracy.
- Remaining: actual Whisper inference and labeled video timing benchmark, Windows Qt validation, speaker clustering, background suppression, visual restoration, live mixer sync, full regression completion and all earlier release gates. Not RC7 acceptance.

### Speaker Refinement development
- Automatic Sherpa mode adds bounded complete-link embedding review (2–24 groups, at least two non-overlapping turns per candidate, max four 3-second samples per group, minimum pairwise cosine 0.88). Explicit speaker counts unchanged; no forced cap. Threshold is experimental and not calibrated. Long-cue classifier no longer concatenates disjoint VAD intervals.
- Optional analysis-only FFmpeg bandpass via VNVOICE_SPEECH_FILTER=bandpass, default off. Not music separation; may impair some voices. No new model download.
- 36 targeted tests passed on Linux; real FFmpeg and mock model tests. Actual Sherpa embedding integration, classifier accuracy, Windows UI, full regression, music separation and all prior release gates remain open. Not RC7 acceptance.

### Visual & Workspace Integration development
- Atomic legacy subtitle removal and duplicate ROI schedule optimization, synchronized pre-rendered MP4 audition, selected cue summary, two-row position controls and responsive render cancellation implemented. Added opt-in workspace geometry smoke script.
- Still open: visual restoration quality, moving region keyframes and benchmark; full Inspector, true realtime mixing, preview of edited subtitle overlay, all-tab responsive acceptance, full regression, Windows Qt/installer/DPI QA, model inference/accuracy and all previous outstanding requirements. No RC7 acceptance. See reports/VISUAL_WORKSPACE_INTEGRATION.md.

### Workspace completion development
- Added bounded stepped ROI keyframe syntax (no interpolation), edited subtitle snapshot in pre-rendered Mixer preview, endpoint display and stricter window-size smoke checks. 12 targeted tests passed; full regression timed out. Real model inference, Windows Qt/DPI, actual edited-subtitle preview render, realtime mixing, full Inspector, visual quality and prior gates remain open. Not RC7 acceptance.

### Local Translation development
- Added optional HY-MT1.5 1.8B Q4_K_M (llama.cpp Python CPU) and OPUS-MT zh-vi INT8 (CTranslate2) to existing Gemini selector, local-only inference, per-cue progress/cancellation, metadata preservation, explicit optional installer and inference check. Gemini unchanged as default. No real weights or Windows GUI verified; dependency sync persistence, context, checkpoints, quality benchmarks and previous RC7 gates remain open. Not RC7 acceptance.

### Lightweight Offline Translation development
- Removed main-environment translation pip installs; SentencePiece declared in project; OPUS uses CT2 and minimal shared-vocab tokenizer; conversion in disposable environment only. HY-MT uses local portable llama-server, manual CPU runtime acquisition. Existing model paths retained. Pending actual tokenizer parity, real inference, Windows installation, automatic runtime discovery beyond PATH/project/explicit path, mid-cue cancellation and all previous release gates. No RC7 acceptance.

### Task workflow review development
- Reviewed task entry points and execution flows; fixed shared cancellation reset, active worker guard, explicit cancel status, callback completion order, per-request translation snapshot, Gemini batch progress/cancel/resume and atomic audio output. See reports/TASK_WORKFLOW_REVIEW.md for task-by-task remaining gaps. No new dependency. Not RC7 acceptance; all previous release gates retained.

### RC7 Reliability & Translation Workspace (18.0.5rc2)
Fixed TaskRunner failed retry, checkpoint completion guard, truncated WAV cache check, atomic single TTS output, isolated queued ASS snapshot, OCR PDF timeout/progress/cooperative cancellation, separate translation source and compact engine controls. See reports/RC7_RELIABILITY_UPGRADE.md. All previous open requirements remain open; no RC7 acceptance. Desktop durable queue, offline translation resume, real inference, Qt/Windows and portable validation remain outstanding.

### Smart Subtitle Extraction development
Added ROI-based video OCR, Tesseract local engine, experimental local PP-OCRv5 adapter, sample-grid cues, confidence review, atomic OCR checkpoint and conservative Hybrid alignment. See reports/SMART_SUBTITLE_EXTRACTION.md. Pending actual ONNX and Whisper inference, original-frame timecode refinement, bounding-box tracking/removal integration, Windows Qt/DPI, portable packaging and real-media quality benchmarks. All previous release gates remain open.

### RC7 Preview, Session & Timeline Reliability
Fixed undefined reset variable blocking video open, source attach/reload, media diagnostics, restored seek, OCR/Hybrid result navigation and correct SRT choice, confidence styling and bulk speaker refresh; added actionable vector timeline buttons and optional role column. See reports/RC7_PREVIEW_SESSION_RELIABILITY.md. Not RC7 acceptance; Windows Qt/media/DPI, real AI inference and all previously open gates remain. Narration button is separate audition, not synchronized realtime mixing.

### RC7 OCR Review & Checkpoint Reliability
Added sample OCR at playback position, explicit rescan, checkpoint schema validation and visible empty-result diagnostics. See reports/RC7_OCR_REVIEW_CHECKPOINT.md. Original-frame refinement, tracking, actual ONNX/Whisper inference, realtime mixer and all prior release gates remain open. Not RC7 acceptance.

### RC7 OCR Timing Refinement
Optional local-grid boundary refinement implemented. Original-frame PTS precision, missed-cue recovery, persistent refinement checkpoint, real-film evaluation, GUI/Windows, ONNX inference, and all other prior gates remain open. Not RC7 acceptance.

### RC7 OCR Engine Readiness
Added opt-in RapidOCR 3.10.0 installation with constraints from existing environment; explicit pinned model downloads and SHA-256, local dictionary metadata handling, preflight before scan/test, retry of empty complete checkpoints. 19 targeted tests passed; real RapidOCR download/inference, Windows installer and Qt not verified. All prior open items remain open. See RC7_CUMULATIVE_ROADMAP.md and reports/RC7_OCR_ENGINE_READINESS.md.


### RC7 — Translation cleanup
- Removed OPUS-MT INT8 UI, runtime, converter and installer route at user request (translation quality). Existing model files are not deleted. Gemini and HY-MT retained. HY-MT preflight checks local model and executable before queuing. Previous roadmap gates remain open.


## RC7 Runtime & OCR Reliability — remaining acceptance
See reports/RC7_RUNTIME_OCR_UPGRADE.md for implemented changes and remaining scope.

### Task ownership and acceptance metrics
Atomic claims and PID identity recovery guard in TaskRunner/TaskSupervisor, heartbeat in TaskRunner, and labeled paired-cue quality scoring added. GUI-wide orchestration, worker isolation, live hung-process remediation, real labeled benchmarks and all prior pending rows remain open. See reports/RC7_OWNERSHIP_ACCEPTANCE.md.

### RC7 native PTS refinement and resume (18.0.5rc5)
- Optional OCR boundary pass now decodes original frames in bounded windows with FFmpeg showinfo PTS and passthrough output. Source-relative timestamps are matched by frame ordinal; invalid or incomplete pairing fails explicitly. Coarse OCR continues on the sampling grid, so missed short captions and coarse-only VFR timing remain open.
- Per-boundary decisions are persisted atomically with a coarse-result identity and replayed through existing overlap guards. Force rescan invalidates refinement decisions. Uncertain transitions retain the coarse boundary. Checkpoint resumes skip resolved and unresolved decisions unless explicitly rescanned.
- Remaining: dynamic ROI/tracking, missed-cue recovery, full PTS initial scan, actual OCR inference and labeled media quality, ASR acoustic alignment, adaptive speaker calibration, TTS/dubbing, modular responsive workspace, visual restoration, realtime mixer, installer lock and Windows/Portable QA. All prior unresolved requirements remain open; no RC7 acceptance.

### RC7 ASR runtime and timing safety (18.0.5rc6)
- Cancellable audio extraction, phase-weighted monotonic ASR progress, conservative onset clamp and invalid retry timestamp rejection. See reports/RC7_ASR_RUNTIME.md. All outstanding requirements retained; actual inference and Windows/portable acceptance pending.

### 18.0.5rc7 — Dubbing, Speaker & Workspace Safety
- Cancellable FFmpeg tempo conversion; bounded per-cue mixing, peak-scan cancellation, Windows-oriented mapped-file cleanup; indexed speaker overlap detection; stale removal ROI result guards; refreshed timeline summary. See reports/RC7_DUB_SPEAKER_WORKSPACE.md.
- All earlier release gates remain open. No RC7 completion claim; actual model inference, dynamic ROI, real-time mixer, acoustic timing, calibration, responsive Windows QA, dependency lock and offline portable are outstanding.

### 18.0.5rc8 — Extended Subtitle Removal Schedules
- Up to 256 timed intervals (32 consecutive ROI groups), balanced FFmpeg enable expressions and bounded command length; OCR transfer uses the new interval limit without merging gaps. Existing stepped keyframe limit unchanged.
- Dynamic ROI tracking, restoration quality, full Inspector, realtime mixer, model accuracy, unified runtime and Windows/Portable acceptance remain open. No RC7 completion claim.

### 18.0.5rc9 — Advanced Region & Timeline
- Increased timed schedule bounds to 2,048 intervals and 128 groups; long filter script path for preview/export; tested full interval count on synthetic media. Manual stepped ROI interpolation and playback/editor selection isolation implemented.
- Automatic dynamic ROI detection/tracking, continuous visual restoration and film-quality benchmarks remain open. Full Inspector, realtime mixer, adaptive clustering, acoustic alignment, unified GUI-wide task scheduler, adaptive resource lifecycle, dependencies lock, Windows GUI/DPI, actual AI inference and portable offline acceptance remain open. No RC7 completion claim.

### 18.0.5rc10 — OCR Single-frame Recovery
- Fix for reported missing OCR page records, including isolated-frame retry. Linux regression: 563 passed, 1 skipped. Windows reproduction and actual video acceptance remain open; prior backlog unchanged.

### 18.0.5rc12 — Native Window & Startup Diagnostics
- Source GUI launcher without cmd, native frame-aware geometry recovery, explicit hidden console flags and rotating startup/task logs. Linux full regression 568 passed, 1 skipped. Actual Windows startup, multi-monitor/DPI, all workspaces, models and portable remain unverified; all earlier open requirements retained. See reports/RC7_NATIVE_WINDOW_STARTUP.md.

## RC7 rc13 — tích hợp sáu hạng mục nghiệm thu
- Inspector nhóm biên tập câu + mixer Qt live gain/mute/solo: đã viết mã, chưa chạy Qt; mastering trực tiếp/sample-accurate và GUI nghiệm thu còn mở.
- Theo dõi ROI OCR lấy mẫu trong vùng tìm kiếm: có đề xuất lịch tự động, thử video tổng hợp; tracker liên tục, benchmark phim và resume riêng còn mở.
- Chất lượng: bổ sung CER cả câu thiếu/thừa, lệch sớm; còn thiếu tập dữ liệu có nhãn, suy luận model thật và DER.
- TaskWorker GUI: khóa liên tiến trình, audit SQLite, heartbeat; API/CLI, tiến trình/checkpoint thống nhất và governor thích nghi toàn phần chưa hoàn thành.
- DPI: script ma trận Qt; Windows DPI thật chưa nghiệm thu.
- Portable: cập nhật builder PyInstaller và kiểm tra tài sản; chưa build/chạy trên Windows sạch, chưa chứng nhận inference/offline.

### RC7 rc14 — quality and runtime hardening
See reports/RC7_NEXT_ACCEPTANCE.md. Shared API/GUI admission, overlap-aware mapped-label DER, multi-line ROI proposal, mixer reentrancy/paused seek, stricter DPI report validation and portable candidate checks. Full Inspector, realtime mastering, continuous tracking, labeled actual inference, CLI/preview integration, resource lifecycle, native Windows DPI and clean-room portable remain open.

### RC7 rc15 — OCR acceleration and embedded streams
- Delivered: explicit soft text subtitle extraction, bounded larger OCR batches, batched selective verification, scan/refinement reader/cache reuse, elapsed-time reporting, exact ROI proposal cache, live preview gain validation/expired-track handling, bundled OCR path fixes, quality acceptance CLI entry point.
- Existing 4 FPS balanced, 12 FPS precise and 2 FPS fast sampling retained. Crosscheck cache identity changed. No silent approximate skip added.
- Open: all rc14 release gates, continuous tracking, initial PTS scan and short cue recall, end-to-end Chinese OCR/ASR/speaker quality and speed benchmark, full Inspector and realtime mastering, CLI/preview shared runtime, native Windows 11/DPI and actual clean offline portable. See reports/RC7_OCR_ACCELERATION.md. No Stable claim.

### RC7 rc16 — OCR temporal consensus and outlined subtitles
- Fix frame-by-frame ASS fragmentation with conservative long-Han temporal consensus, observed-spelling frequency vote, bounded gap repair and Chinese-only isolated noise filtering. Add optional white/black outline filter in scan, trial and PTS refinement; prevent pathological short-cue results from replacing current editor content. Keep original sample checkpoint.
- Real supplied-video 8-second sample: old supplied ASS has 86 events starting before 8 s; new 4 FPS Chinese-only narrow ROI with outline filter produces 4 cues (some recognition errors remain). Different settings; not a controlled speed benchmark. All previous open gates remain; full-film accuracy, Windows, GUI and portable not verified.

### RC7 rc18 — OCR preview parity
- Same optional crosscheck in trial and scan, batch trial, Chinese-only script-aware verification and warning, bounded confidence; new crosscheck cache identity. See reports/RC7_OCR_PREVIEW_PARITY.md. Actual RapidOCR inference and all earlier unresolved release gates remain open.

### RC7 rc19 — Adaptive OCR & Recovery
- Exact post-filter cache and sparse ROI tracking resume implemented; CPU budgeting for OCR/decode. 96 targeted tests passed. Real 8-second excerpt retains 4 cues with recognition errors and no reduction in OCR calls. Full regression timed out; all remaining release gates retained. See reports/RC7_ADAPTIVE_OCR_RECOVERY.md.

RC7 rc20: Smart Installer diagnostics and lock added. Windows installation, offline and full regression remain open; all previous functional backlog remains.

### RC22 media recovery
OCR and thumbnails isolate video input; ASR AAC retry implemented. Real damaged AAC, recovery duration alignment, Qt playback logs, shared recovery cache and speaker/export integration remain open. All earlier release gates retained.

### rc23 — Precision Intelligence remaining work
- Benchmark ASR/OCR CER and timing against rc22 on labeled films; evaluate Paraformer/SenseVoice, PP-OCRv5 Server and forced alignment.
- Improve speaker, translation, TTS, voice reference, dubbing, dynamic ROI and mastering with real quality evaluation; finish Inspector, unified runtime, Windows DPI and clean Portable acceptance.
- Hybrid review is source-preserving; automatic multimodal correction and many-to-many alignment remain open.

### rc24 — Grouped fusion and reference quality
- Added exact normalized group evidence (up to four adjacent cues per source, bounded duration, overlap and ambiguity checks), preserving source text and timings. GUI marks groups with uncertain OCR. No automatic correction.
- Added streaming clone-reference signal audit in GUI (duration, sample rate, RMS, peak, near clipping, quiet blocks); no noise/speaker classification or automatic rejection.
- Added SRT corpus CER comparison independent of segmentation. Human reference required; timing and DER remain separate. 42 targeted tests passed on Linux. All prior open requirements remain, including actual model upgrades, forced alignment, quality benchmarks, native Windows and clean portable.

### rc25 — Translation, speech signal and timing quality
- GUI translation audit rejects count, blank content and metadata changes before replacing cues, flags unchanged text, residual Han in Vietnamese and digit changes (heuristics only).
- Long-form TTS GUI enables streaming signal validation of cached/new chunks, retries once on invalid output; direct API default unchanged for compatibility. No ASR transcript verification yet.
- SRT benchmark adds union interval coverage precision/recall, missed/extra milliseconds; not cue boundary accuracy. Updated obsolete hybrid path test to exercise both preference modes.
- Open: actual model integrations Paraformer/SenseVoice, PP-OCRv5 Server, acoustic forced alignment, labeled CER/DER benchmarks, semantic/contextual local translation, ASR TTS verification, speaker/music reference checks, continuous ROI, mastering, Inspector, runtime, Windows and portable gates. No complete release claim.

### 18.0.6rc1 — Precision integration preview
Optional local Sherpa ASR adapters, Server OCR selection, TTS transcript review and contextual HY-MT. See reports/PRECISION_INTEGRATION_PREVIEW.md; all unresolved release gates remain.

### 18.0.6rc2 — Precision ASR Recovery
Whisper gap recovery (bounded VAD + dual decode), optional independent local Sherpa confirmation on recovered segments, glossary hotwords, punctuation segmentation, dock minimum sizing. See reports/PRECISION_ASR_RECOVERY.md. All previous unresolved gates remain; no full acceptance.

### 18.0.6rc3
Stage-level Whisper checkpoint and ASR review implemented; per-window resume, Sherpa resume, retention, true acoustic forced alignment, adaptive preprocessing beyond quiet gain, model accuracy benchmarks and all prior incomplete release gates remain open. See reports/PRECISION_ASR_STAGE_RESUME.md.

### 18.0.6rc4
Sherpa block resume, verified Whisper gap checkpoint, upstream dependency validation, word-confidence retry heuristic and strict-subset boundary benchmark. 61 targeted tests passed; full suite timed out. All previous incomplete gates remain, including forced alignment and actual Windows/model quality acceptance. See reports/PRECISION_ASR_RESUME_TIMING.md.

### 18.0.6rc5
Optional local character CTC alignment adapter with bounded Viterbi path and GUI integration for Chinese Whisper/Hybrid; no validated model bundle, real inference or CER/timecode benchmark yet. Speaker sample deduplication and clipping guard added. 52 targeted Linux tests passed; full regression timed out after 88%. All previous incomplete gates remain open. See reports/PRECISION_CTC_ALIGNMENT.md.

### 18.0.6rc6
Deep optional clone-reference transcript/speaker review and navigable subtitle quality audit. 30 targeted tests passed; full suite timed out after 43%. Model inference, native GUI acceptance and all earlier open gates remain. See reports/PRECISION_REFERENCE_REVIEW.md.

### 18.0.6rc7 — Smart export names
GUI output naming, accepted subtitle autosave, format selection and stale dubbing attachment protection implemented. Existing chapter/job cache names remain unchanged for resume compatibility; general media collision reservation is GUI-session only. 40 targeted tests passed; full regression interrupted. All prior outstanding quality, runtime, UI, native Windows, model and portable acceptance gates remain open. See reports/SMART_EXPORT_NAMES.md.

### 18.0.6rc8 — Clone Workspace & Reference Preparation
Clone responsive reflow, reference processing, transcript generation, output audition and rollback of registered files implemented. Remaining: music/noise classification, labeled real model benchmark, persistent per-reference quality report, complete Inspector, true realtime mastering, dynamic ROI, restoration, unified runtime, native DPI and portable acceptance. All preceding unresolved items remain open.

### 18.0.6rc9 — Duration-aware mastering & Inspector safety
- Video mix is padded/trimmed before loudness measurement, sidechain and fades, with validated WAV duration. Mixer Pro exposes ducking, normalization and fades; audition and render share the same settings. FFmpeg mixer uses adaptive thread budget.
- Subtitle sorting moves existing table items rather than recreating them (preserves role metadata, review highlighting and tooltips); refresh timeline; explicit Inspector edits/additions respect loaded video duration.
- Remaining: native realtime PCM mastering (Qt live mix remains gain/mute/solo only), full Inspector undo and review revalidation, unified preview/CLI resource lifecycle, continuous dynamic ROI and restoration, model inference and labeled CER/DER quality, Windows DPI and clean offline portable acceptance; all previous unresolved gates remain. See reports/MASTERING_INSPECTOR_SAFETY.md.

### 18.0.6rc10 — Recognition Workspace & Model Safety
- Delivered collapsible recognition sections, compact grids, checked-state painting, mode-aware speaker controls and optional verifier fallback. Actual Qt geometry/DPI and real model inference not verified here. Remaining gates from rc9 and earlier are NOT closed: realtime PCM mastering, complete Inspector, dynamic ROI and restoration, unified task/resource lifecycle, actual CER/DER and alignment, translation/TTS/voice quality, native Windows and clean offline portable. See reports/RECOGNITION_WORKSPACE_MODEL_SAFETY.md.

### 18.0.6rc11
ROI compaction, live fade and preview CPU budget added. Continuous tracking, restoration quality, real-time DSP, full resource scheduling, actual model inference, Windows/DPI and portable acceptance remain open alongside all previously pending items. See reports/ROI_PREVIEW_RESOURCE_UPDATE.md.

### 18.0.6rc12
Preview RMS ducking with cancellable analysis, clone-reference DC and block level statistics. 54 targeted tests passed. All previous unresolved gates remain, including true realtime PCM mastering, noise/music classification, actual models, continuous ROI, complete Inspector/runtime, Windows and portable. See reports/ADAPTIVE_AUDIO_PREVIEW.md.

### 18.0.6rc13 — Completion update (not Stable)
- Optional one-pass TTS regeneration of ASR-flagged chunks, compare with the same ASR model and retain original unless CER improves; does not establish actual pronunciation accuracy.
- HY-MT glossary per task, relevant terms only, checkpoint identity includes glossary. Portable HY-MT root and llama.cpp bundling fixed; local FFmpeg discovery during build.
- Remaining gates: all earlier unresolved items, native Windows/PySide6, full regression, real AI inference and labeled CER/DER, continuous ROI/restoration, complete Inspector, real-time PCM mastering, unified runtime, release lock and clean offline portable acceptance.

### rc14 — local ASR setup
Installer, repair, conditional download resume and offline verification integrated. Publisher archive checksums are not pinned; recorded hashes detect subsequent local changes. Actual downloads, Sherpa inference, word alignment, accuracy benchmark and Windows/portable GUI acceptance remain unverified. Other outstanding subsystems unchanged.

### 18.0.6rc15 — Editor history
Unified bounded committed subtitle edit history; 41 targeted tests passed. Native Qt, speaker lock restoration, full regression and previous release gates remain open. See reports/EDITOR_HISTORY.md.

### 18.0.6rc16 — Adaptive dubbing refit
Bounded actual-frame retry within speed policy, impossible timing preflight and source duration safety. 44 targeted tests passed. Simultaneous dialogue, semantic shortening, real model/Windows and all prior unresolved gates remain open.

### 18.0.6rc17 — Quality Center
Local report history and GUI reader for six workflows; translation glossary and same-source/speaker consistency warnings. Remaining: unify standalone TTS, speaker, render and failure reports; semantic quality and persistent translation memory; prior release gates unchanged. See reports/QUALITY_CENTER_UPDATE.md.

### 18.0.6rc18 — Speaker Director Workspace
Mode-aware compact layout, conservative cue support, combined-label guard, speaker quality reports. Model DER/Qt/Windows still pending; other backlog unchanged.

### 18.0.6rc19 — Execution Quality Integration
Shared GUI/API execution evidence and status filtering, standalone TTS header and main render file evidence. 66 targeted tests passed. Execution records are not source-linked; no full runtime coverage or quality certification. Other backlog and release gates remain open. See reports/EXECUTION_QUALITY_RC19.md.

### 18.0.6rc20 — Workspace Layout & DPI Safety
Audio dock height and button clipping mitigation, toolbar wrapping, compact controls and geometry checks. Prior functional backlog remains open. Native Qt and Windows DPI verification required; see reports/WORKSPACE_LAYOUT_RC20.md.

### 18.0.6rc21 — Pipeline Precision & Reliability
Full regression 740 passed, 1 skipped. Media pipeline, timing and output integrity improved; this does not establish AI accuracy. Remaining gates: native Windows Qt/DPI, real-model CER/DER and alignment, continuous ROI, intelligent restoration, full real-time DSP, unified runtime, dependency locking and clean-machine offline portable acceptance. Prior unresolved functional scope remains open.

## RC22
Local ASR: bilingual Paraformer support, bounded empty-decode retry, checkpoint revision. Real inference and cross-block timing remain unverified.

### RC23 – Cross-language prosody
- Opt-in coarse rhythm and relative energy matching implemented. Still open: real multilingual TTS evaluation, source speech isolation, emotion and pause transfer, Windows GUI acceptance and earlier open release gates.

### RC24 — Smart Subtitle & Dubbing Alignment
- Measured TTS timing review, exact zero-padding recovery, aggregate overrun reports and source-linked alignment with session persistence and manual original-subtitle association. Small-overlap repair is confirmation-based and undoable.
- Remaining: real model/Windows acceptance, semantic shortening with verification, alternative synthesis of overlong cues, more flexible acoustic/semantic alignment, automatic source/translation association after arbitrary manual edits, and all previously open release gates. No partial narration is published on unresolved conflicts. See reports/SMART_SUBTITLE_DUBBING_RC24.md.

### RC25 — Dubbing pause recovery
- Conditional exact-zero internal pause compression, measured per-cue review, corrected Off-mode review and stricter tail preservation. Semantic shortening, alternative TTS synthesis, real-model/Windows acceptance and all earlier open gates remain outstanding.

### RC26 — Measured Dubbing Fit
- Actual FFmpeg fitting in GUI timing review, shared fitting helper, measured overflow. Review does not render the final mix. Semantic shortening, alternative synthesis, emotion transfer and previous acceptance gates remain open.

### RC27 — Clause Recovery & Startup Resilience
- Alternative synthesis of overlong punctuation-separated clauses implemented with bounded retries and cache reuse; semantic equivalence and naturalness still require real-model listening/ASR. Semantic shortening, emotion/pause transfer, unified runtime, Windows and all other unresolved release gates remain open.

### RC28 installation
- Implemented unified setup entry point, verified ASR TLS, explicit local import, Poppler provisioning/discovery, additional OCR language and Turbo smoke setup. Windows execution, live SSL fallback, model inference, cold install, offline portability, dependency lock pinning across machines remain acceptance blockers. Other prior backlog remains unchanged.

### RC29 Local ASR acoustic subdivision
Long VAD regions are decoded again at candidate energy valleys; reject empty or substantially inconsistent child transcripts. This is not forced alignment or speaker-turn detection. Still requires real Paraformer/SenseVoice evaluation on supplied film and reference transcript. RC28 installer Windows/SSL and full regression remain unverified.

### RC31 — Recognition & Translation Workspace
Compact mode-aware action strips and model management; no change to ASR or translation inference. Existing backlog remains, including actual Qt/Windows DPI acceptance, real model accuracy/segmentation, and Portable Offline cold install.

### RC32 — Refined Recognition & Translation Workspace
Centered bounded workspace, responsive field pairs, compact translation controls and theme-specific local colors. Native Qt/Windows geometry, DPI, live inference and previous functional/Portable Offline acceptance gates remain open.

### RC36 — Theme Library
Eight presets and one personal palette implemented with JSON interchange, contrast checks and persistence. Native Qt/Windows visual verification, specialized legacy QSS and media overlay contrast, DPI and actual wallpaper/opacity acceptance remain open. Prior functional backlog unchanged.

### RC38 music foundation remaining
- Full transitive CPU dependency solver, safe transactional installation/repair and model provisioning; verify actual shared-runtime compatibility before changing venv.
- ACE-Step real 15/30-second CPU inference, RAM and audio quality measurement; Windows Qt and portable acceptance.
- RC39 song generation, RC40 stems, RC41 timeline/mastering, RC42 unified production remain planned.

## RC40
- Native ACE-Step.cpp integration, optional CPU-only installer, hash checks and benchmark. Model inference and Windows UI/portable validation pending; legacy Python audit retained.

## RC41
- Default model selection fixes the request contract; actual Windows registry and 15/30s CPU synthesis remain unverified. Multi-model routing, verified retry, true step progress, separate music cancellation, stems, timeline, mastering and native portable acceptance remain open.

## RC42
- User RC41 benchmark confirms 30s CPU synthesis. Longer duration 15–180s, VAE profiles, lyric density, stage-aware progress and audio diagnostics implemented; >30s and experimental VAE profiles not yet validated on Windows.
- Remain: lyrical fidelity, model switching, stem separation, timeline/mastering, full portable and Qt acceptance. Legacy Python integration superseded for GUI; legacy scripts retained.

## RC43
- Guarded opt-in low-memory mode implemented; unverified on Windows for >30 s. Keep standard policy and require explicit confirmation.
- Single-track editing, waveform overview, cloud lyric draft and video/library shortcuts implemented. Remaining: range preview and interactive timeline, two-pass mastering, stems, song extension/remix, full portable music acceptance, native Qt acceptance, lyric accuracy and all earlier outstanding items.
