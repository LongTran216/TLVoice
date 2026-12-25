## RC1093 · Slideshow Manifest Integrity & Timecode Guard

- Giới hạn manifest 2 MiB; từ chối số không hữu hạn, boolean giả dạng số, định dạng ảnh không hỗ trợ và schema thời lượng trộn lẫn.
- Siết kiểm tra liên tục timecode xuống 2 ms; kiểm tra narration trước khi probe thời lượng trong workflow ghép video.
- 49 kiểm thử mục tiêu pass; chưa nghiệm thu Python 3.11/Windows, GUI, Portable Offline hoặc benchmark TTS phần cứng thực tế. Xem `RC1093_CHANGE_REPORT_VI.md` và `VERIFY_RC1093.bat`.

## RC1091 · Still-image video/audio composition & TTS stability diagnostics

- Thêm nguồn ảnh tĩnh tùy chọn trong workspace video. Khi chọn ảnh thay video, ảnh được giữ toàn khung trong suốt thời lượng track thuyết minh; tạo visual track 1280×720 H.264 với giới hạn 2 luồng CPU, rồi đi qua pipeline phối âm hiện có. Có kiểm tra nguồn thay đổi, hủy tác vụ và xuất nguyên tử. Phiên làm việc tự lưu/khôi phục cả đường dẫn ảnh.
- Cải thiện thông báo pause TTS Adaptive: báo RAM khả dụng/tổng RAM thực đo, ngưỡng admission và việc model đã được nhả; hướng dẫn tiếp tục từ checkpoint thay vì thông báo ngưỡng cố định không chính xác. Không đổi engine VieNeu ONNX/CPU, precision hay chất lượng âm thanh.
- Kiểm thử mục tiêu cuối: 68 passed, 1 skipped; `compileall` PASS. Chưa benchmark trên Dell Vostro 5568 thực tế, chưa xác minh toàn bộ suite hoặc GUI Windows.

# RC3 – Performance profile for 8 GB RAM / GeForce 940MX

- ASR backend selection now validates CTranslate2 CUDA compute types. Auto mode uses CPU/int8 when a legacy GPU reports float32 only; explicit CUDA can still use float32.
- Runtime diagnostics now include GPU VRAM usage, CUDA compute types, selected ASR backend, and selected OCR backend.
- Added a Windows diagnostic launcher and a documented target-device benchmark procedure.
- No unverified NVENC, OCR CUDA, or TTS CUDA path is enabled by default.

## RC2 · Main Window Presentation Extraction & Dependency Audit (ứng viên tái cấu trúc)

Tách các Qt presentation primitives khỏi `main.py` sang `main_widgets.py`, giữ symbol/call-site hiện hữu; thêm AST dependency audit, báo cáo eager imports và lazy dependency SCC, kiểm thử hồi quy cấu trúc. `main.py` giảm 1.059 dòng (13.845 → 12.786); `MainWindow` vẫn còn 393 phương thức, chưa tách workflow controllers. 173 kiểm thử chọn lọc đạt, 1 skipped; full suite 9.653 items chưa hoàn tất do timeout; chưa nghiệm thu GUI/Windows/model thật. Xem [báo cáo RC2](RC2_REFACTOR_REPORT_VI.md) và `reports/rc2_architecture/`.

## RC1086 · Recognition Integrity & Coherent Background (checkpoint)

Khử nền tuần hoàn dựa trên hai phía, giữ vùng ASR lặp kéo dài để kiểm chứng, nâng gate video dài ZH/VI. 208 unittest pass, benchmark tín hiệu và replay archive; chưa nghiệm thu native/Windows. [Báo cáo](docs/RC1086_RECOGNITION_INTEGRITY_VI.md).

## RC1086 · Bilingual Evidence (checkpoint kiểm định)

Tích hợp kiểm chứng nội dung bằng engine độc lập, Zipformer VI tùy chọn, lọc nền có bảo vệ và căn biên có đồng thuận. 9 node hồi quy tồn đọng đã pass; benchmark DSP VI/ZH cho kết quả trái chiều, chưa nghiệm thu native hoặc phim dài. [Báo cáo](docs/RC1086_BILINGUAL_EVIDENCE_VI.md).

## RC1086 · Evidence Convergence (checkpoint chưa nghiệm thu)

Ưu tiên view có bằng chứng VAD, giảm lượt giải mã không hiệu quả, căn biên số 0 của đề xuất mới và bảo vệ receipt; sửa kiểm tra fingerprint mixer. Đo Whisper Tiny thật với fixture tiếng Anh, chạy lại kiểm thử Qt và hồi quy. Xem [báo cáo và cổng còn thiếu](docs/RC1086_CONVERGENCE_VI.md). Không phát hành RC1087.

## RC1086 · Selected Deep Recovery (ứng viên mã nguồn)

Chọn riêng vùng nghi thiếu, xử lý toàn bộ lựa chọn theo nhóm với PCM/model dùng chung và ngân sách theo nhóm, bỏ quét độc lập, giữ thanh trạng thái khi co giãn, giải thích điều kiện kiểm chứng. Benchmark CPU Tiny thực và kiểm tra Qt. Xem [phạm vi và giới hạn](docs/RC1086_SELECTED_DEEP_RECOVERY_VI.md). Không chứng nhận Windows/Portable/R01–R15.

## RC1082 · Unified Recognition Convergence (ứng viên mã nguồn)

Hợp nhất báo cáo vùng dư, giữ vùng dưới 80 ms, điều phối theo nguyên nhân của vùng liên tục, phân biệt đối chứng discovery/confirmation, kiểm chứng mọi cặp mốc thời gian, tránh CTC trên PCM zero. Hoàn thiện phụ đề có hướng dẫn ràng buộc snapshot và nghe vùng chưa phủ phân trang. Xem [phạm vi và giới hạn](docs/RC1082_UNIFIED_RECOGNITION_CONVERGENCE_VI.md), VERIFY_RC1082.bat, BENCHMARK_RC1082.bat và reports/rc1082. Chưa chứng nhận Windows/model thật/full regression/Portable Offline.

## RC1081 · Adaptive Recovery Convergence (ứng viên mã nguồn)

Đo độ phủ tăng/giảm theo từng công đoạn; giữ phần dư chính xác sau đối chứng độc lập/CTC; gộp cửa sổ kiểm chứng trùng; chuyển phần dư sang review khi lợi ích vòng Whisper quá nhỏ; không chọn tùy tiện timecode khi view khớp chữ nhưng lệch mốc. Xem [phạm vi và giới hạn](docs/RC1081_RECOVERY_CONVERGENCE_VI.md), VERIFY_RC1081.bat, BENCHMARK_RC1081.bat và reports/rc1081. Không thêm model; chưa chứng nhận Windows/full regression/model thật/Portable Offline.

## RC1080 · Adaptive Acoustic Recovery Engine (ứng viên mã nguồn)

Điều phối view PCM raw/gain/band theo phổ và độ bảo toàn tín hiệu; giữ kiểm chứng hai beam; không lưu checkpoint phục hồi yếu/rỗng ở tuyến adaptive; bảo vệ từng câu mới trên PCM zero và đối chứng độc lập. Xem [phạm vi và giới hạn](docs/RC1080_ADAPTIVE_ACOUSTIC_RECOVERY_VI.md), VERIFY_RC1080.bat, BENCHMARK_RC1080.bat và reports/rc1080. Không thêm model; chưa chứng nhận Windows/full regression/model thật/Portable Offline.

## RC1079 · Adaptive Recognition Quality Controller (ứng viên mã nguồn)

Chặn phục hồi chữ trên mục tiêu PCM bằng 0; giữ phần đuôi đảo lời nói khi chia cửa sổ; báo cáo vùng nghi thiếu, vùng ngắn, biên thời gian và kiểm chứng hoãn dựa trên kết quả cuối. Xem [phạm vi và giới hạn](docs/RC1079_ADAPTIVE_RECOGNITION_QUALITY_VI.md), VERIFY_RC1079.bat, BENCHMARK_RC1079.bat và reports/rc1079. Không thêm model; chưa chứng nhận Windows/full regression/model thật/Portable Offline.

## RC1078 · Intelligent Recognition Orchestrator (ứng viên mã nguồn)

Cache quét bù VAD tự động theo PCM và phạm vi bằng chứng; ràng buộc checkpoint tổng hợp với bản đồ thực; giữ nguồn, bảng, khóa vai và giao dịch công bố ASR; phân biệt trạng thái worker và phụ đề. Xem [phạm vi và giới hạn](docs/RC1078_INTELLIGENT_RECOGNITION_VI.md), VERIFY_RC1078.bat, BENCHMARK_RC1078.bat và reports/rc1078. Không thêm model; chưa chứng nhận Windows/full regression/model thực/Portable Offline.

## RC1077 · Unified Recognition & Recovery Controller (ứng viên mã nguồn)

Tách 19 phương thức điều khiển phục hồi phụ đề khỏi MainWindow, hợp nhất phép quét độ phủ, giữ rõ vùng dưới 100 ms, bảo vệ dữ liệu khi duyệt và siết điều kiện dừng/checkpoint. Xem [phạm vi và giới hạn](docs/RC1077_UNIFIED_RECOVERY_VI.md), VERIFY_RC1077.bat, BENCHMARK_RC1077.bat và reports/rc1077. Chưa chứng nhận Windows, model thực tế, full regression hay Portable Offline.

## RC1076 · Unified Architecture & Story Workspace (ứng viên mã nguồn)

Tách controller Truyện dài, hợp nhất transport/checkpoint hai engine, chống kết quả cũ ghi đè nguồn mới và giảm phụ thuộc vòng. Xem [phạm vi, benchmark và giới hạn](docs/RC1076_ARCHITECTURE_VI.md), VERIFY_RC1076.bat, BENCHMARK_RC1076.bat, reports/rc1076. Không yêu cầu model mới; chưa chứng nhận Windows, model thực tế, toàn bộ hồi quy hoặc Portable Offline.

## RC1075 · System Integrity & Recovery (ứng viên mã nguồn)

Sửa phạm vi và câu quá dài, phân biệt xử lý/duyệt/hoàn tất, phục hồi AI theo lỗi, nhật ký kết quả đồng nhất. Xem docs/RC1075_SYSTEM_INTEGRITY_VI.md, VERIFY_RC1075.bat và báo cáo reports/rc1075. Không yêu cầu model mới; chưa chứng nhận Windows, model thực tế, toàn bộ hồi quy hoặc Portable Offline.

# RC1072 — task and evidence reliability candidate

- Serialize local cancellation with final completion; reject cancellation of terminal jobs.
- Bypass optional evidence cache on lock timeout without publishing. This may duplicate inference under contention.
- 215 tests and 20 subtests passed on Linux (Python 3.13); native Windows/model validation pending.

# RC1072 — resource hardening candidate

- Check cancellation immediately after OS and local lock acquisition; release lock before aborting.
- Ignore invalid optional RAM telemetry in CPU budgeting; reject boolean resource history schema.
- 206 tests and 20 subtests passed on Linux; Windows and real-model validation pending.

# RC1072 foundation candidate — cache hardening follow-up

- Reject redirected ASR evidence cache paths and checkpoint pruning ancestors, including Windows reparse points via existing linked guard.
- Skip storing evidence exceeding the reader size limit.
- Add three regression tests. Windows/model benchmarks remain pending.

## RC1072 — Foundation (partial candidate)

[Phạm vi và giới hạn](docs/RC1072_FOUNDATION_VI.md) · VERIFY_RC1072.bat

## RC1071 · Narrative Engine 2.13 / Native Boundary Integrity (ứng viên)

[Phạm vi, benchmark và giới hạn](docs/RC1071_POSTPOSED_BOUNDARY_VI.md) · VERIFY_RC1071.bat · BENCHMARK_RC1071_STORY.bat · BENCHMARK_RC1071_BOUNDARY_REPLAY.bat

# RC1070 – Adaptive Target Planning & Native Context Retry (candidate)

[Phạm vi, benchmark và giới hạn](docs/RC1070_TARGET_CONTEXT_VI.md) · VERIFY_RC1070.bat · BENCHMARK_RC1070_STORY.bat · BENCHMARK_RC1070_CONTEXT_REPLAY.bat

# RC1066 – Narrative Engine 2.8 / Source Turn Linking (candidate)

- Source-only retrospective speech completion, explicitly reported answers, corroborated self-identification and enumerated turns bounded by independent witnesses. +11 named suggestions on actual story; 684 targeted tests. No real Qwen inference. See docs/RC1066_ENGINE28_SOURCE_TURNS.md.

# RC1066 – Narrative Engine 2.7 / Source Descriptor Ownership (candidate)

- Reuse finite grammatical ownership for local unnamed descriptors; explicit name paths, separate provisional filter/count and AI authorization. +1 named, +12 provisional on the actual source; 661 targeted tests. No real Qwen inference. See docs/RC1066_ENGINE27_SOURCE_DESCRIPTORS.md.

# RC1066 – Narrative Engine 2.5 / Source State (candidate)

- Bounded named subject state across consecutive narrative sentences and title-aware finite speech clause ownership. Weak suggestions only; +16 on real source, 607 targeted tests, reference scores unchanged. No real Qwen inference. See docs/RC1066_ENGINE25_SOURCE_STATE.md.

# RC1066 – Narrative Engine 2.4 / Source Coreference (candidate)

- Extend same-line postposed speech ownership and bounded pronominal subject continuity; preserve source/manual roles. 575 targeted tests; +11 suggestions on the real source, reference scores unchanged. No real Qwen inference. See docs/RC1066_ENGINE24_SOURCE_COREFERENCE.md.

# RC1066 Revision N — Scoped Identity Graph (checkpoint)

- Explicit author renaming/naming graph; weak short-name and retrospective event retrieval for first AI pass only; feedback identity graph export. 460 targeted tests; offline coverage unchanged. See docs/RC1066_REVISION_N_IDENTITY_GRAPH.md.

# RC1066 Revision M — Focal Identity & Dialogue Run Planning (checkpoint)

- Bounded two-sided focal reflection proposals; anonymous finite-predicate grammar shared with named actors; keep short utterance runs together in AI planning. 446 targeted tests; no actual Qwen inference. See docs/RC1066_REVISION_M_FOCAL_IDENTITY.md.

# RC1066 Revision I — Adaptive AI Memory & Narrative Evidence (checkpoint)

- Runtime-aware batch/cache limits, opt-in KV Q8 and story-only 4K context, actual-token preflight, sampled RAM telemetry and low-memory boundary guard.
- Source-bound SQLite historical evidence and chronological review option, cache namespace isolation by memory profile.
- Full-novel dry-run benchmark; no inference, actual RAM or accuracy claim. See docs/RC1066_REVISION_I_ADAPTIVE_MEMORY.md.

# RC1066 Revision E — Discourse Grounding (checkpoint)

- Discover missing identities from Unicode-correct, independently corroborated narrative speech tags; no quote-only or guessed identity.
- Check exact subject ownership and bounded pronoun/implicit viewpoint; correct weak unconfirmed attribution only with explicit unambiguous evidence.
- Extend reader/author audit and AI veto; invalidate old scene AI checkpoints by policy version.
- Real novel: 9 added suggestions, 1 corrected prior suggestion, 241 targeted tests passed. Not a production or accuracy certification. See docs/RC1066_REVISION_E_DISCOURSE.md.

# RC1066 — Bounded Narrative Evidence (candidate)

- Default bounded narrative evidence pass; 137 additional unverified suggestions on real novel source.
- Regression and reproducible benchmark; see docs/RC1066_NARRATIVE.md.
- Full narrative architecture and Windows production acceptance remain pending.

## RC1065 — Adaptive Offline Translation

- Budget the actual single-segment HY-MT prompt instead of contextual JSON; skip unused context planning. Keep Qwen/Gemini paths unchanged.
- Opt-in bounded task-local exact translation reuse with verified model, known speaker, same timing block, advisory audit and conflict guard. Retain row IDs, metadata, checkpoint and cancellation checks.
- 25 new synthetic tests; 19/25 on RC1064, 25/25 on RC1065. Mock-provider benchmark 120→10 calls, identical output; no real model speed or quality claim.

## RC1064 — Long-Story Semantic Intelligence

- Route six legacy attribution modules and the final actor-switch veto through shared narrative-only evidence. Reject masked material in permissive retrospective and perception clauses; preserve confirmed roles and source offsets.
- 33 targeted cases (RC1063 16/33; RC1064 33/33); selected story and recent regression through RC1050 evidence gate. No real-model or production certification.

## RC1063 — Speaker Identity Resolution

- Share turn-vote admission across scheduling and final application; reject cross-cluster PCM conflicts, incompatible direct voice evidence, and overlapping cues before inference. Preserve direct votes, identity vetoes and score bounds.
- 485 selected tests passed across 43 files; all five groups passed RC1050 evidence gate. 16 new cases (baseline 0/16, RC1063 16/16). Synthetic evidence only; no real-model or production certification.

## RC1062 — Speech Completeness Intelligence

- Preserve lexical boundaries and numeric signs in insertion admission, contextual memo keys and final CTC cue matching.
- Detect threshold-level in-cue speech holes on the PCM sample grid; retain unresolved evidence after a single same-text retry; guard final cancellation.
- 612 selected tests passed across 46 files; 26 new tests (baseline 7/26, RC1062 26/26). All four groups passed RC1050 evidence gate; no real-model or production certification.

## RC1061 — Intelligent Recognition Director

- Plan uncertain-cue retries against remaining shared audio before quota selection and grouping; do not publish shared-budget-limited retry aggregates.
- Continue independent gap verification after oversized-window denials while budget remains; preserve evidence policy and cancellation.
- 528 selected tests passed across 35 files (14 new), all four groups passed RC1050 evidence gate. Synthetic A/B: 0 → 1 accepted short cue in each of two constrained-budget scenarios; no real-model speed or production certification.

## RC1060 — Comprehensive Quality Acceptance

- Add per-pair strict CER including missing/extra cues, union time coverage and all-reference speaker label accuracy with overlap requirement; preserve legacy metrics.
- Validate labeled inputs, bind CLI report to input SHA-256 and atomically publish without overwriting input.
- 479 selected tests passed across 30 files (22 new); all five groups passed RC1050 evidence gate. Synthetic score demonstration only, no real-model/Windows certification.

## RC1059 — CPU Performance Engineering

- Index contextual speaker anchors and rival evidence by time, preserving inclusive 30-second horizon, stable ordering and existing verification policy.
- Replace dense nonzero PCM index arrays with boolean edge lookup for exact digital-padding and conflicting-tail trimming.
- 515 selected tests passed (44 files; 20 new). Native NumPy/synthetic A/B: 30,000 anchors and 749 queries 2695.435 → 41.932 ms including index build; mock-embedding verifier 176.576 → 124.082 ms, identical outputs and call order. No real-model or Windows acceptance.

## RC1058 — Unified Smart Workspace

- Independent durable local presets for single-video and batch production, explicit confirmation on first use, strict schema and bounded reads. Never carry source-specific removal ROI into a new session; require reconfirmation when the source changes. Revalidate voice and Gemini credentials before queue creation.
- Hide inactive Gemini controls for offline engines; HY-MT also hides contextual style/prompt controls. Restore controls on mode change; keep text and engine selection.
- Selected regression: 426 passed, 1 skipped (30 files; 38 new). No Qt/Windows or real model acceptance.

## RC1057 — Temporal Visual Reconstruction

- Pro motion recovery: retain up to two raw prior crops under the same 8 MiB retained-data budget. Compose two verified adjacent translations; independently verify older donor against current frame. Only fill occluded/out-of-bounds nearer donors and never bypass a visible-nearer veto. Reset history on incompatible ROI, missing evidence or failed link. No extra template search.
- Pro motion checkpoint policy 1057; disabled motion retains policy 1047. Report older donor pixel/frame counts.
- 794 selected tests passed (69 files, 14 new). Native synthetic A/B MAE 25.290957 → 24.271338 fixed; 24.066284 → 22.741709 moving. Extra runtime; no real-video or production certification.

## RC1056 — Natural Voice Director

- Exact PCM clock for audio-only sequential exports, retain true gaps and 250 ms tail; unity-speed clock bypasses fitting. Report output frames and sample rate.
- Snapshot cue metadata and voice map; check selected clips after planning, review callbacks, mixing and before publication. Preserve prior output on failure. Metadata guards are not absolute protection against concurrent writes.
- 593 selected cases passed on 60 files, 12 new (A/B 0/12 vs 12/12). Synthetic WAV: 120 clips, 1,440 artificial samples removed, same nonzero PCM hash. No real model or production certification.

## RC1055 — Offline Translation Production

- Add opt-in HY-MT1.5-1.8B Q4_K_M subtitle translation, shared llama.cpp CPU lifecycle, pinned SHA-256 installer without Qwen download. One cue per request, explicit languages, no cloud fallback. Preserve metadata and resume with model-bound checkpoint. No claim of real model quality or speed.
- 731 selected pytest cases passed on 51 files (19 new); model/runtime downloads and actual Windows inference not exercised.

## RC1054 — Deep Narrative Intelligence

- Apply shared narrative evidence filtering to legacy discovery, direct attribution, subject/actor inference, memory, local and retrospective turn tags, unified attribution and event bridges. Keep original text, offsets and manual confirmations.
- Reject ambiguous casefolded project identities and aliases to omitted identities; check cancellation during chapter scan.
- 1,607 distinct selected tests passed; 28 new cases, A/B 13/28 vs 28/28. No real-model or production certification.

## RC1053 — Cross-Scene Speaker Intelligence

- Add up to eight reserve PCM spans per cluster, prioritize four original dispersed spans, retain four primary embedding calls maximum per cluster.
- Check PCM ownership across sampled banks before pruning overlap-conflicting merge candidates. Preserve complete-link threshold and optional secondary veto.
- Synthetic WAV A/B: same valid baseline, four additional merge opportunities with fake embeddings. 466 selected tests passed. Not a real DER or production benchmark.

## RC1052 — Adaptive Acoustic Recovery

- Retry tight VAD residuals only after structurally valid padded primary evidence cannot be projected. Preserve two-pass agreement and existing budget; defer retries behind original candidates.
- Cache blocked raw evidence separately from accepted pass evidence; revalidate PCM, language and projection before reuse. Add diagnostic counters and final cancellation check.
- Synthetic A/B: 0/8 -> 8/8 recovered; 6 -> 14 seconds of fake-model input, not a speedup. 686 selected tests passed with execution evidence. No production certification.

## RC1051 — Recognition Architecture Consolidation

- Share half-open interval subtraction across speech-first, point, timeline, deep and indexed recovery; retain per-task thresholds and context.
- Use mutable occupied interval index in legacy and selective recovery, preserve original cue protection and update after acceptance.
- Synthetic PCM A/B: 199.599 -> 24.191 ms, identical output and model-stub calls; 881 selected tests passed. No production certification.

## RC1050 — Integrated Production Acceptance

- Require per-file collection and per-node phase completion evidence in addition to JUnit; explicit JSON shard plans, schema 10, fail closed on incomplete evidence.
- Stream source hashing, expand config and fixture coverage, clear inherited Python optimization, reject hidden JUnit outcomes.
- 619 selected tests passed on 42 files, including 34 new. No production certification.

## RC1049 — Deep Runtime Optimization

- Limit Pro motion box filters to exact repair halo; retain global photometric gate and reject conclusive motion conflicts early. Native synthetic A/B identical output SHA-256; 97.38% fewer filter elements.
- Reuse verified adapter digest in TTS inventory, maintain full HF inventory scan; guard Whisper/RapidOCR warm leases using Windows change time; reject invalid optional RAM byte telemetry.
- 760 selected tests passed, 22 new. No Windows/NTFS/Qt/model/portable certification.

## RC1048 — Professional Workspace Redesign

- Group production settings into three scrollable tabs with persistent session choices, conditional Pro motion control and missing voice validation. Bind effective Pro motion policy to production/batch checkpoint identity.
- Keep FFmpeg-only removal workspace, hide ROI controls for soft subtitles, reject stale source/selection comparisons, bind seek cache to source signature and enforce byte budget.
- 815 selected tests passed, one skipped (PySide6 unavailable), 95 files; 26 new cases. Actual callback A/B rejects 7/7 stale cases while retaining valid output. No Windows/Qt/DPI/portable certification.

## RC1047 — Motion-Aware Visual Recovery

- Add bounded adjacent-frame integer translation evidence to Pro export with unique texture anchors, strict global and local photometric validation, raw-only clean donors and spatial fallback. Never cache temporal output as spatial evidence.
- Retain Balanced and single-frame preview behavior; optional API motion_aware=False. Report accepted motion frames and changed pixels.
- 600 selected tests passed across 58 files; 12 new cases. Native synthetic A/B reduces caption ROI MAE 7.4–11.0% with additional CPU cost. No real-video, Windows/Qt or portable certification.

## RC1046 — Intelligent Voice Production

- Snapshot transcript review input lists and all original audio signatures before inference; reject changed future clips before decoding and keep existing post-review checks.
- Mark changed audio evidence explicitly stale, including previously clean rows after TTS retries. Stale evidence is not eligible for automatic retry or reuse. Keep old CER only as historical evidence; protect current audio and scratch candidates.
- Check numeric notation even with unrelated transcript errors when explicit digit sequences agree; retain manual interpretation and conservative replacement policy.
- 876 selected tests passed across 94 files; 15 new cases, RC1045 3/15. Native PCM fixtures and mocked recognizers, no real-model or Windows/Qt/portable acceptance.

## RC1045 — Semantic Translation Intelligence

- Prioritize same-block source repeats and relationship examples over distant lexical hints; mark blocks and sparse retry boundaries, trim distant examples first, and snapshot both provider inputs. Bump contextual translation checkpoint policy.
- Audit explicit signs and rates against the entire digit-run chain, compound clock separators, and repeated translation consistency only within a known speaker/context block. Advisory checks only, no automatic semantic rewriting.
- 556 selected tests passed across 47 files; 21 new cases (RC1044 7/21). No new models/dependencies; no real-model translation or Windows/Qt/Portable acceptance.

## RC1044 — Advanced Narrative Reasoning

- Synchronize ordered movement and reset evidence in scene and relationship memory. Remove explicit departures from recent active evidence; a vocative or a guessed assignment cannot restore presence. New explicit speech or return can supersede a departure. Preserve bounded TTL and non-mutating observers.
- Mask quoted text and recognized attribute lines before narrative facts, including project hints, scoped title relations, shared clause evidence, perspective and continuity. Use parse-local masked text caching; preserve source spans and confirmed assignments. Recognize comma after temporal reset in movement scan. No extra AI calls, models or dependencies.
- 1,443 selected regression cases passed across 117 distinct files; 31 new cases, RC1043 6/31. Text fixtures only, no model or Windows/Qt/Portable certification.

## RC1043 — Contextual Speaker Intelligence

- Require independent exact cue PCM identities for combined and contextual gender profile anchors when collected. Reuse existing timing overlap protection; exclude missing, repeated and cross-speaker PCM from profile anchors and profile-dependent targets. Keep legacy list callers compatible, direct decision and independent local-turn policy unchanged. Both GUI and autonomous combined paths request PCM identities; contextual workers collect them automatically even on cache hits.
- Check cancellation before returning voice classification after final progress. No new models or dependencies.
- 869 selected tests passed, 2 skipped (109 distinct test modules; 19 new cases, RC1042 2/19 including integration checks). Native WAV with simulated classifiers: three identical anchor clips no longer create a three-sample profile; three distinct anchors retain prior behavior. No real-model DER or Windows/Qt certification.

## RC1042 — Adaptive Multi-Engine Intelligence

- Preflight Mandarin consensus windows before spending the 120s / 100 selected-window quota. Share exact rounded overlap geometry with independent analysis; exclude unusable text, negative geometry and invalid/high no-speech probabilities. Rank safely and admit later affordable candidates. Require both verifier installations before model load; keep the existing two-verifier lexical acceptance gate and do not modify excluded rows.
- Report admission reasons, deferred windows, planned duration and verifier readiness; check cancellation before publishing even on final/no-work progress callbacks. No new dependencies or models.
- 751 selected tests pass (86 files, 16 new). RC1041 2/16 on new suite, including new report fields. Native PCM analysis with simulated recognizers: high-no-speech quota starvation 120s -> 2s decoded, zero -> one corrected row; overlap starvation zero -> one corrected row; missing second verifier 1 -> 0 model calls. No real-model/Windows/Qt/production certification.

## RC1041 — Autonomous Recognition Intelligence

- Adaptive selective recovery reuses reliable relative ASR results across exact decoder inputs with the same beam in one task. Retain separate location-specific stage checkpoints, distinct confirmation settings, and independent handling of empty or weak cross-region results. Bound additional result cache to 32 entries. Snapshot decoding options and check cancellation before checkpoint writes and after the final progress callback.
- Report before/after VAD coverage in samples and regions; not a transcript-completeness score. Preserve numeric diagnostics without transcript leakage.
- 622 selected tests pass across 70 distinct files, 10 new cases (RC1040 1/10, including new diagnostic fields). RC227 historical expectation corrected to retain a cue with a large timing conflict, as already required by RC874; no relaxation of application policy.
- Synthetic 12s PCM with simulated ASR: 6 -> 2 calls for identical repeated clips; under four-call cap, mixed clips recover 2 -> 3 rows. No real-model accuracy, Windows/Qt, or production certification.

## RC1040 — Production System Acceptance

- Require structured source model smoke evidence with engine/version/model/fixture identity, validated metrics and successful process exit. Isolate scratch outputs and recheck speech bytes before/after inference and at end of acceptance. Share strict metric validation with portable verifier. Source acceptance schema 9; still not release certification.
- 512 selected tests passed across 45 files, 25 new. Historical RC199 positive mock now provides mandatory reports and checks schema 9. Full collection output 8103 before final three tests; command timed out after output. No Windows/Qt/model-real/portable certification.

## RC1039 — Performance Intelligence

- Share validated raw WAV digests for independent ASR checkpoint/evidence lookups; preserve key formula and existing recovery epochs. Bound private task-local fingerprint LRU to 64, require trusted Windows change token for reuse and recheck on hits. No model/dependency changes.
- 595 selected tests pass across 66 files, including 10 new cases; RC1038 0/10 including 6 new-API checks. Correct one RC293 historical assertion to expect discarded stale Preview data; application behavior unchanged.
- Native SHA-256 benchmark with 12 requests on 16 MiB WAV: 12 -> 1 full hashes, 201327120 -> 16777260 bytes, 0.198129 -> 0.017767 seconds on Linux. Not inference or Windows production certification.

## RC1038 — Unified Professional Workspace

- Cache portrait caption safe positions with a bounded 256-entry LRU, keyed by text, position, duration and geometry-relevant style; bypass oversized text. No change in position math.
- Coalesce completed timeline preview results into a single update request per poll; preserve individual result handling and cancellation.
- Composer transport ignores stopped-source callbacks, skips redundant clock/range/slider updates, protects drag and signal state, and explicitly seeks to zero on replay after end of media.
- 217 workspace and 291 recent-RC selected tests passed (508 distinct); 21 new cases. Broad 115-file run incomplete; one pre-existing RC293 test expects stale preview data and fails on both RC1037 and RC1038. No actual Qt/Windows certification.

## RC1037 — Temporal Visual Intelligence (exact recurring frames and colour change evidence)

- Use a shared bounded recent-frame LRU for OCR ROI, visual glyph candidates, Balanced repair and Pro patch repair. Each cache retains at most four entries and 8 MiB of pixel arrays by default, not four times the prior byte budget. Match source pixel values, geometry, dtype and shape exactly; return independent repaired arrays. Keep fallback uncached.
- Restore exact previously observed OCR evidence when a frame returns during the refresh cooldown without postponing the next actual OCR. Detect chromatic changes using maximum absolute BGR channel differences at the existing thumbnail size, retaining global and tiled thresholds. Withhold stale boxes for unverified changes.
- 457 selected tests passed in 52 files, 9 new cases (RC1036 0/9, including one new API). Native 6s recurrent exact-background video: 12 -> 2 each OCR, glyph detection and inpainting; 2.222 -> 0.745s; identical decoded SHA-256. Not motion-compensated inpainting; no Windows/Qt or real-video production certification.

## RC1036 — Natural Speech Intelligence (sample-exact natural scheduling and reference identity)

- Schedule video-target natural-no-overlap dubbing in integer PCM frames, sharing the measured clock between review and export. Preserve real gaps and zero-tail safeguards without new tempo transforms. Reject actual overflow and preserve the old target. Keep display milliseconds and original subtitle metadata separate from the sample spans.
- Reuse verified reference audio digests through the shared bounded memo with actual change-token validation; full rehash on unsupported filesystem. Reject final review cancellation and revalidate borrowed inputs after the last callback. Keep existing cache key contents and model dependencies.
- 742 selected tests passed on 92 files; 12 new cases, RC1035 4/12. Native PCM benchmark: 24 clips at 1000.5 ms each, exact 576288-sample output accepted instead of false overflow; 276 artificial gap samples eliminated in slack test. 30 reference hash requests: 30 -> 1 full hash with unchanged token. Synthetic TTS, no actual model quality or Windows/Qt/portable certification.

## RC1035 — Offline Language Intelligence (warm artifact verification and safe translation reuse)

- Reuse verified SHA-256 digests for unchanged local Qwen model/runtime artifacts via the shared bounded in-process digest memo; track actual change tokens where supported, fall back to full hashing without a token. Keep the artifact-content checkpoint identity unchanged.
- Separate offline translation input identity from subtitle presentation fields. Preserve current style on return, snapshot source cues, validate the runtime identity before publishing checkpoints, retain partial results on cancellation, and do not renew the completed checkpoint TTL on read. Local translation checkpoints use a new namespace; Gemini and web-exchange input keys remain unchanged.
- 498 selected tests passed across 52 files, including 14 new cases (RC1034 7/14). Real synthetic file benchmark: 130 MiB -> 0 bytes hashed on warm verification, 130 MiB -> 1 MiB when only DLL changes. No actual Qwen inference, HY-MT integration, Windows/Qt or Portable certification.

## RC1034 — Long Story Intelligence (alias-aware continuation and narrative evidence)

- Share conservative alias-based continuation vetoes between automatic attribution and manual reconciliation, including restored project confirmations and the two direct UI edit paths. Preserve independent confirmations. Mark an explicit unknown assignment as pending.
- Mask quoted material and information rows in project-memory hints and scene evidence. Validate cited name boundaries in the full source row and ignore quoted scene-transition phrases. No new model or dependency.
- 1,276 selected tests passed in 107 files; 26 new cases passed, RC1033 6/26 (includes new API and static wiring tests). No historical test expectations changed. No real-model or Windows/Qt/Portable certification.

## RC1033 — Precision Speaker Intelligence (nonduplicated temporal support)

- Compute explicit support over unique time, conservatively using the lowest overlapping score for the same speaker. Duplicate annotations cannot inflate the support score. Preserve coverage-only behavior for genuinely unscored turns.
- Reject invalid explicit scores as zero support and normalize unknown identities instead of treating them as named speakers. Preserve different-speaker overlap protection.
- 649 selected tests passed, 2 Qt tests skipped (85 files); 18 new cases passed, RC1032 5/18. No historical test expectations changed. No real-model DER, Windows, GUI or Portable certification.

## RC1032 — Acoustic Reasoning Intelligence (exact VAD rescue reuse and beam guard)

- Reuse exact post-processing PCM evidence in built-in Speech-First rescue within one scan window, project relative detections at each offset, and avoid charging duplicate requests against the three-call budget. Respect cache disable, cancellation, and custom detector contract. Report exact reuse metrics.
- Preserve user-selected high beam instead of reducing it to six on difficult acoustic regions.
- 998 selected cases passed across 153 files; 19 new cases passed. A/B RC1031 3/19 vs RC1032 19/19, including new API cases. Synthetic PCM and simulated detector only; no Windows, real model, or Portable certification.

## RC1031 — Intelligent Recognition Orchestrator (shared lexical recovery admission)

- Use RC1012 boundary-aware text policy for gap, retry, selective/legacy recall, independent verification, timing review and multi-engine consensus. Keep raw character offsets separate; preserve word boundaries in joined candidates. Reject invalid verifier intervals explicitly.
- Salt accepted retry and aggregate gap checkpoint conclusions with lexical policy; invalidate old independent accepted result keys, retain compatible raw per-view caches and recompute agreement. Existing release-scoped checkpoint namespaces may still require rebuilding.
- 795 distinct selected cases passed across 122 test files; 26 new cases, A/B RC1030 3/26 vs RC1031 26/26 (one new API case). A larger 74-file group timed out and is not counted. No historical test expectations changed. No real-model, Windows, GUI or Portable certification.

## RC1030 — Production Quality Intelligence (subtitle technical acceptance)

- Require exact per-row content evidence, matching full timing coverage, consistent speech coverage and report counts before technical readiness; pending regions block acceptance.
- Check subtitle boundaries against the current source duration in the completion workspace; unknown or nonpositive duration is not accepted. Retain manual review and explicit unverified export confirmation.
- 570 selected tests passed, 1 Windows-only skipped (80 files), including 19 new cases. A/B RC1029 1/19 vs RC1030 19/19; four cases exercise the newly supported duration parameter. No historical test expectations changed. No production, real AI, GUI or Portable certification.

## RC1029 — Unified Application Architecture (shared storage and commit state)

- Migrate 11 independent storage paths to the shared atomic publisher; preserve serialization and durability policy. Delegate web translation JSON export from MainWindow to the translation module.
- Publish resource forecast history in memory only after successful disk write. Windows sharing retry, independent temporary files and failure cleanup across migrated paths.
- 479 distinct selected tests passed, 1 Windows-only skipped. 27 new cases pass vs 6/27 on RC1028, including one new API case. No Windows/model/Portable certification. MainWindow modularization, task API and cross-task cache remain open.

## RC1028 — Intelligent Visual Processing (localized OCR refresh and exact Pro repair cache)

- Detect localized thumbnail changes using area-averaged tiles alongside the existing global difference; preserve the existing minimum refresh interval and stale OCR-box withholding policy.
- Cache only successful stroke-level Pro repair candidates when original local context, box coordinates, geometry and padding match exactly. Bound the added cache to 8 MiB; retain existing full-frame fallback and preview behavior.
- Native synthetic 6s static-caption export: 60 → 1 OpenCV inpaint calls, 1 OCR call each, identical decoded BGR SHA-256; elapsed 1.242 → 0.584 s (single run). Localized disappearance fixture: old boxes persisted for 3 additional frames in RC1027, withheld in RC1028.
- 283 distinct selected tests passed (170 visual/OCR/hybrid + 113 direct recent RC tests), including 8 new cases. No Windows, real AI models, moving-background temporal inpainting or Portable certification.

## RC1027 — Semantic Dubbing Intelligence (advisory content and timing guards)

- Flag word-boundary and explicit numeric-marker discrepancies even at zero normalized CER; keep notation-only cases for listening rather than automatic TTS retries. Reject improved CER candidates that still have collapsed lexical discrepancies.
- Check audio identity after progress callbacks and before returning the entire ASR review. Read-only dubbing checks reject stale evidence or missing audio. Raw ASR transcript caches remain reusable; comparison is recalculated.
- Add advisory pre-TTS Vietnamese text-density check based on available slot and selected speed; show affected row numbers and lexical discrepancy labels in the existing GUI. No change to text, timestamps, natural playback speed, or model.
- 441 selected tests passed (68 files); 19 new cases, RC1026 5/19 vs RC1027 19/19. Two existing tests now require rejection of mixed-generation reports, then verify cache behavior on a stable rerun. No model/Windows/GUI/Portable certification.

## RC1026 — Contextual Language Intelligence (translation recovery and context integrity)

- Share partial JSON recovery between Gemini and local Qwen, including a leading translations/lines object wrapper; recover only complete unique allowed rows. Handle Qwen length termination and reject other abnormal termination; verify model identity before salvaging partial rows. Align Qwen output instructions with object response format.
- Restrict speaker examples to compatible context blocks; cross-block exact repetitions are terminology-only. Reject blank speaker identities. Bump context policy to invalidate earlier translation checkpoints.
- Reuse atomic JSON publication for translation checkpoints; check cancellation after final progress. Preserve source metadata and existing opt-in completed-cache policy.
- Advisory numeric separator adjacency and boundary-aware lexical comparison, preserving locale dot/comma alternatives; no automatic semantic rewriting.
- 373 distinct selected tests passed (169 translation/workflow + 218 prior focus, 14 overlap). 17 new cases: RC1025 6/17, RC1026 17/17. No real-model, Windows, full regression or Portable acceptance.

## RC1025 — Persistent Character Intelligence (reference integrity)

- Select independent chronological samples across all subtitle rows; reject overlapping spans and exact duplicate decoded PCM before counting embeddings.
- Revalidate source, model and cancellation after cache-hit progress; bounded model digest reuse and conservative cache disabling when change token unavailable.
- Shared atomic storage and process lock for character profiles, optimistic snapshot check and voice binding validation before saving; maintain schema 1 and existing model fingerprints.
- 712 distinct selected cases passed (218 focus + 522 recognition, 28 overlap); 13 new cases, A/B RC1024 1/13 versus RC1025 13/13. Combined 171-file attempt timed out; no claim of full regression, real-model, Windows or Portable acceptance.

## RC1024 — Adaptive Recognition Intelligence (grouped padding admission)

- Recognize grouped residual windows that can fit only after exact-zero outer PCM padding reduction; split into singleton contexts without increasing decode limits or dropping targets.
- Reuse bounded primary padding evidence across ranking, admission and execution; preserve full-context preference, native timing and existing cues.
- 522 selected tests passed (94 files), including nine new cases; synthetic PCM/fake ASR A/B: four budget-constrained cases move from 0 to 400 ms proposed coverage with one authorized call. Correct obsolete RC813 instrumentation, retaining original assertion. Windows, real-model and broader adaptive routing acceptance pending.

## RC1023 — Unified Speech Evidence (exact decoded PCM)

- Canonical PCM SHA-256 for complete VAD maps and full-audio Sherpa results: ignore RIFF metadata only, preserve exact mono 16 kHz PCM16 samples and inference-specific identity.
- Separate raw-file, wave and libsndfile digest memo namespaces; check sample count, decoder version, model identity, cancellation and source mutation.
- Revalidate VAD cache hit after progress callback; avoid duplicate failing fallback inference.
- 197 selected tests passed; FFmpeg/libsndfile A/B fixture: 3 -> 1 VAD scans and Sherpa misses (simulated inference). Windows/real-model/full acceptance pending.

## RC1022 — Production Release Candidate (acceptance hardening)

- Fail closed on malformed ASR segments, silent speech fixtures and invalid Sherpa turns; shared by source and frozen smoke.
- Restrict Whisper inventory to supported names and add explicit offline build mode with cached dependencies only.
- Six disjoint selected regression groups: 2,016 passing cases, 301 files; reproducible verification runner and JUnit evidence.
- Update obsolete RC67 and mock OCR setup test assumptions; retain prior failure logs. Windows, real-model, full regression and Portable certification pending.

## RC1021 — System Architecture Consolidation (atomic storage)

- Shared atomic JSON, byte and text publication for eight existing modules; preserve caller-owned schema, serialization, size limits and checkpoint semantics.
- Bounded retry for Windows sharing/locking errors, independent temporary files, and cleanup that does not mask the original error.
- Atomic SRT publication (UTF-8 BOM retained), unique durable music checkpoints; keep OCR checkpoint writes non-fsync to avoid adding per-sample disk barriers.
- Selected regression and A/B fault-injection reports in reports/rc1021_*.log. Windows, real-model and full architecture acceptance pending.

## RC1020 — Autonomous Production Workflow (generation-aware recovery)

- Recover newer backup checkpoints after interrupted primary writes; preserve legacy precedence except for a digest-bound upgrade snapshot.
- Recheck dependency and output stamps during stage commit; invalidate uncommitted stages on failure.
- Reject batch completion when effective configuration changes during processing; detect newly registered voice references mid-run.
- 121 workflow tests and 51 recent regression tests passed (172 total); native FFmpeg synthetic resume reused 3 stages and executed only export. Windows and real-model acceptance pending.

## RC1019 — Unified Resource Director (foreground demand and safe admission)

- Reserve background CPU capacity during parent lock waits; prevent nested child admission from replacing ownership.
- Run non-TTS preflight before model handoff; retain TTS memory-check ordering.
- Skip redundant preview-slot telemetry at zero/full capacity and reject malformed RAM/RSS values.
- 488 distinct selected tests passed; 13 new targeted tests (RC1018 1/13, RC1019 13/13). Windows/native model performance pending.

## RC1018 — Professional Media Workspace (timeline interaction and repaint)

- Match short subtitle/role hit testing to painted minimum width, including viewport clipping and topmost order.
- Skip duplicate snapped single/group drag preview and repaint requests; avoid identical playback clock label writes.
- Optimize retained internal source timeline waveform clipping and cursor repaint; do not restore it in the simplified composer UI.
- 357 selected tests passed; Windows/Qt and full workspace acceptance pending.

## RC1017 — Visual & Subtitle Intelligence (exact OCR evidence reuse)

- Share export-local bounded exact ROI OCR box cache for Balanced/Pro removal, including empty results.
- Compare against last OCR anchor as well as previous frame; withhold stale OCR boxes while detected changes await refresh.
- Native synthetic Pro A/B: 12 to 1 OCR calls, identical decoded output; 252 selected regression tests passed. Windows and diverse real-video acceptance pending.

## RC1016 — Natural Adaptive Dubbing (conflict-driven digital tail recovery)

- Preserve speech samples, onset, internal pauses and selected speed; remove only required exact-zero PCM suffix in natural no-overlap mode. Share recovery for review and render, with per-cue diagnostics and task-local reuse.
- Fix natural review slot capacity reporting. Preserve output on unresolved overflow.
- Synthetic A/B: 1500 ms case now exports with both speech clips intact and no shift; Windows and real-model acceptance pending.

## RC1015 — Contextual Translation Engine (experimental offline Qwen)

- Explicit local Qwen CPU subtitle engine using managed runtime, bounded contextual batches and existing metadata-preserving apply path; Gemini stays default.
- Separate artifact-bound local checkpoints, no cache for unverifiable running service, no online fallback.
- 718 selected tests passed in three groups; real-model quality, HY-MT, full story regression and Windows acceptance pending.

## RC1014 — Narrative Intelligence (continuity and chronology)

- Share same-paragraph quote inheritance vetoes for automatic attribution and manual correction; preserve ordinary continuations and explicit independent labels.
- Invalidate dependent suggestions on a turn boundary or correction; guard against self-vocatives, response particles and combined question punctuation.
- Use chronology-aware project identities for numbered chapters; keep exact-source confirmed assignments and legacy unordered IDs.
- 940 selected regression tests passed (126 files, including 21 new cases); synthetic A/B 7 unsafe inherited labels to 0. Broader run timed out, real story/model and Windows acceptance pending.

## RC1013 — Speaker Identity Intelligence (evidence guard)

- Validate independent anchors and targets consistently in joint AV review, identity audit and manual resolution; reject overlaps with third cues, duplicate identities and stale anchor snapshots.
- Quarantine modality-conflicted rows from correction references; preserve explicit manual approval, locks and TTS bindings.
- 597 selected tests passed; synthetic A/B rejects five previously permitted unsafe proposals, keeps clean control. No real-model DER or Windows acceptance.

## RC1012 — Precision Recognition Acceptance

- Preserve lexical boundaries and meaningful punctuation in review; invalidate old evidence epoch.
- Add overlap-component temporal CER comparison gate and per-row word/VAD warnings.
- 370 selected tests passed; synthetic fixtures only, real model and Windows acceptance pending.

## RC1011 — Acoustic Evidence Intelligence & Preset State

- Keep applied ASR/speaker preset visible; show Custom when effective snapshot changes, preserve prior state on failure.
- Share exact adaptive region checkpoints between compatible point and individual timeline recognition; do not cache empty primary or retry as evidence.
- Share residual coverage subtraction; flag cumulative internal word gaps and acoustic boundaries for listening review.
- 331 selected tests passed, synthetic A/B 9 to 3 model calls; real Qt/Windows and model acceptance pending. See docs/RC1011_VI.md.

## RC1010 — Unified Recognition Director (bounded gap recovery)

- Count only newly decoded candidates against the gap quota; report deferred and unresolved residuals.
- Prevent incomplete aggregate checkpoints; preserve retry deferrals and reuse positive independent verification.
- Report partial evidence without claiming transcript completeness.
- 188 selected tests passed; synthetic RC1009/RC1010 A/B demonstrates progression through six bounded regions. Real-model/Windows acceptance pending.
- See docs/RC1010_VI.md for remaining scope.

## RC1009 — Recognition and Speaker Workspace

- Put advanced recognition and speaker controls in responsive pairs of panels.
- Apply a Smart recognition configuration while preserving the selected Whisper model and source language.
- Verify preset effects, responsive geometry and speaker modes in the workspace smoke test.

## RC1002 — Linear WAV Cue Integrity

- Verify declared linear WAV/WAVEX data extent before normalization and during cue validation, including PCM24/32 and float formats.
- Preserve previous output and retry only the damaged cue.
- 111 selected regression tests passed; final direct suite 19 passed.

## RC1001 — Failed Model Reacquisition

- Invalidate suspect Whisper/RapidOCR cache before reacquisition within the same composite task.
- Preserve existing references and permit reuse of a successfully reloaded model.
- 248 selected regression tests passed.

## RC1000 – Nested Model Failure Integrity

- Defer eviction of ASR/OCR caches affected by caught nested failures until outer scope exit.
- 244 selected regression tests passed; see docs/RC1000_Nested_Model_Failure_Integrity_VI.md.

## RC998 – Deferred Sherpa Model Handoff

- Preserve valid idle ASR/OCR/TTS leases on Sherpa result cache hits when memory policy permits; force handoff before isolated inference.
- 107 selected regression tests passed, including 5 new cases. See docs/RC998_Speaker_Deferred_Handoff_VI.md.

## RC996 – Actual Model Activity Lease

- Renew Whisper and RapidOCR idle leases only on actual acquisition, not cache-only successful tasks.
- 96 selected regression tests passed; 33 direct tests included. See docs/RC996_Model_Idle_Activity_VI.md.

## RC995 – Indexed PCM Recovery Evidence

- Index interval endpoints by evidence type; preserve legacy lookup, LRU and limits.
- 72 selected regression tests passed; 28 direct tests passed (overlap). See docs/RC995_PCM_Evidence_Index_VI.md.

## RC993 – Vectorized Acoustic Reconstruction

- Vectorize stationary-noise overlap-add, preserving output and sample count.
- Five new tests; 71 selected regression tests passed. See docs/RC993_Vectorized_Acoustic_Reconstruction_VI.md.

## RC992 – Comparable ASR recovery scheduling

- Route-history priority now requires at least as much remaining target coverage and no greater admitted decoder context; preserve queue and budgets. Same-route cost ordering avoids probing unrelated routes.
- A/B synthetic recovery fixture: 700 ms vs 1300 ms proposal coverage with seven calls; 600 ms extra decoder context. 56 direct/related and 105 disjoint selected regression cases passed; final four-case A/B check passed.

## RC991 – Lazy packed ASR materialization

- Hash ordered PCM parts without concatenating on cache hits, identical rejected inputs or budget denial; preserve cache keys and model input.
- 157 selected regression tests passed; 21 direct tests passed (overlap).

## RC990 – Packed ASR planning evidence reuse

- Reuse exact planned signal and edge evidence in primary, filtered and budget-split packs; preserve model input.
- 54 selected regression tests passed; 19 direct tests overlap. Real-model and Windows validation pending.

## RC989 – Adaptive raw recovery

- Reuse original-view distinctness when the unpadded residual fits the budget; read only admitted trimmed PCM in the retry stage.
- 46 final selected regression tests passed; see reports and documentation for overlapping earlier runs and limitations.

## RC988 – Partial ASR evidence reuse

- Reuse structurally valid partial/rejected relative ASR evidence only for exact deterministic pack identity; reapply acceptance and residual recovery gates.
- 90 regression tests and 15 final direct tests passed (overlap); actual model and Windows verification pending.

## RC987 – Packed ASR recovery PCM reuse

- Reuse bounded planning PCM for constrained pack ranking and unresolved alternate preparation; preserve exact samples and report avoided logical reads.
- 77 packed regression tests and 74 selected tests passed (overlap); real model and Windows verification pending.

## RC986 — Shared Acoustic Window Reader

- Shared read-only mapped PCM window reader for acoustic review CLI and GUI bridge; in-place normalization and buffer hashing.
- 98 selected regression tests passed; Windows and real-model benchmark pending.

## RC985 – Direct WAV PCM mapping
- Map shared decoded WAV payload directly for voice classification; preserve raw PCM hash identity and avoid secondary full PCM copy.
- 116 selected regression tests passed; 39 direct tests overlap. Synthetic benchmark in reports; Windows and actual model performance not verified.

## RC984 – Unified speaker resolution integrity
- Enforce identical valid interval and independent reference requirements at proposal, review and apply; reject repeated anchors and duplicate report rows. Use set membership for valid reference IDs.
- 75 selected regression tests passed (40 direct tests overlap); extended suite timed out, not certified.

## RC982 – Speaker correction audition
- Audition original and directly corroborating anchor clips in manual AV correction; retain explicit approval, source guards and undo. Batch checkboxes refresh once.
- 325 regression tests passed, 2 skipped; 73 selected tests (overlap), including 11 new cases; Qt playback and Windows/model benchmarks not verified.

## RC981 – Speaker correction workspace
- Add select all, clear, selected count and cue text/timecode to manual AV correction. Reject repeated and overlapping pair evidence before resolution.
- 229 selected regression tests passed; 39 direct tests overlap. Qt interaction and Windows/model benchmarks not verified.

## RC980 – Independent identity review integrity
- Reject duplicate acoustic verdicts instead of silently selecting the last result. Require nonoverlapping evidence across pairs of identity relationships before reporting split/merge candidates. Manual review only.
- 26 direct tests and 517 selected regression tests passed; groups overlap.

## RC979 – Indexed visual-acoustic window alignment
- Exact interval index replaces full cue scans in read-only AV fusion; overlapping and offscreen evidence policies preserved.
- 42 direct tests passed; two regression groups 153 and 151 passed; remaining groups not completed.

## RC978 – Independent casting profile evidence
- Collect exact PCM region identities for casting profiles; exclude shared or repeated positive votes. Keep conflicting labels as warnings even when VAD is insufficient in group reconciliation.
- 60 selected tests passed; expanded regression did not complete.

## RC977 – Independent speaker merge evidence
- Deduplicate exact PCM within speaker banks and exclude shared PCM across banks before embedding inference. Preserve independent evidence and existing complete-link thresholds.
- 540 selected tests passed, 2 skipped. Synthetic fixtures updated to represent independent PCM; direct cache reuse test retained.

## RC976 – Incremental speaker partition feasibility
- Stop experimental mixed-speaker inference when complete-link groups cannot be repaired by remaining samples; preserve final full-evidence checks.
- 367 selected tests passed, 2 skipped.

## RC975 – Mixed speaker evidence preflight
- Validate every candidate turn before embedding extraction; stop on impossible similarity edges to conserve split budget. Experimental split remains opt-in.
- 271 selected tests passed, 2 skipped.

## RC974 – Speaker casting profile quality gate
- Prune impossible profile sample plans; veto credible opposite classifier labels even when timing cannot support a positive vote; reject incomplete classifier results.
- 267 selected tests passed, 2 skipped.

## RC973 – Speaker evidence integrity
- Reject invalid and overlapping sample spans; require complete secondary evidence for accepted primary spans; reject non-finite embedding norms.
- 256 selected tests passed, 2 skipped.

## RC972 – Speaker refinement inference pruning
- Skip embedding extraction for canonical speaker groups without any non-overlapping merge partner, and groups with fewer than two usable samples. Preserve complete-link and secondary verification.
- 262 selected tests passed, 2 skipped.

## RC971 – Verified fitted checkpoint storage reuse
- Share identical fitted audio payloads across compatible capacity keys using verified hard links, with atomic independent replacement and copy fallback.
- 78 selected regression tests passed.

## RC970 – Compact PCM Spool
- Store only occupied PCM samples in long non-overlapping tracks; reconstruct silence during atomic WAV export.
- 67 selected regression tests passed.

## RC969 – Memory-efficient sparse audio export
- Avoid full mapped-track zero initialization for non-overlapping rendering; emit explicit silence and written ranges only. Preserve overlapping mix path.
- 53 selected regression tests passed, including five new tests.

## RC968 — Sparse Audio Mix Peak
- Scan only occupied PCM ranges for exact post-overlap peak; preserve gain and output.
- Add sparse, cancellation and memmap regression coverage.

## RC967 – Fitted WAV Streaming Copy Integrity

- Combine fitted checkpoint snapshot copying and SHA-256 in a bounded 1 MiB streaming pass, with cancellation and source mutation checks. Preserve WAV validation and existing keys.
- 82 selected regression tests passed; 22 focused tests passed (overlap).

## RC966 – Checkpoint Audio Fit Reuse

- Reuse compatible first-pass FFmpeg transforms on persistent cache misses while publishing each original capacity-specific cache key. Preserve source and executable signature checks, full-frame capacity checks and separate retries.
- 89 selected regression tests passed; FFmpeg benchmark 20 to 1 calls with identical output SHA256.

## RC965 – Cross-capacity Audio Fit Reuse

- Reuse first-pass FFmpeg output across different fitting capacities only when full PCM fits and signatures remain valid; no checkpoint changes.
- 124 selected tests passed; synthetic FFmpeg benchmark 20 to 1 filter calls, identical output SHA256.

## RC964 – Audited Checkpoint Alias Reuse

- Reuse fresh verified unity-speed PCM between reference aliases in offline inventoried checkpoint renders; retain distinct cache keys and regeneration isolation.
- 205 selected regression tests passed; 18 focused tests passed (overlap).

## RC963 – Reference Alias Batch Inference Reuse

- Reuse task-local normalized TTS audio for identical spoken text and registered voice aliases bound to the same reference signature. Preserve preset isolation and persistent checkpoint keys.
- Verify reference content before and after alias reuse; disable ephemeral reuse in quality retry mode.
- 121 regression tests passed; 29 direct tests passed (overlapping).

## RC962 – Shared TTS Reference Verification

- Consolidate initial reference fingerprint and identity check in opt-in shared audio route; keep post-inference and final full digest checks.
- Use reference signature including ctime during fingerprinting.
- 25 direct and 159 regression test executions passed (overlap possible); no real model benchmark.

## RC961 – TTS Idle Engine Handoff

- Release other tracked idle VieNeu SDKs before outer TTS admission memory checks; preserve nested scopes and warm target reuse.
- Fix legacy checkpoint test directory selection (baseline RC960 also failed).
- 162 selected tests passed across two disjoint groups; simulated model/RAM only.

## RC960 – Recovery Coverage Snapshot

- Reuse exact residual coverage queries within an unchanged task-local coverage snapshot, with bounded LRU and invalidation on accepted cues.
- Skip optional raw retry ranking when no further decode is affordable.
- 186 selected regression tests passed; synthetic coverage benchmark only, no end-to-end ASR claim.

## RC959 – Stale Media Work Abort

- Stop obsolete thumbnail groups and waveform decode on source revision.
- 81 selected regression tests passed, including real FFmpeg audio.

## RC958 – Adaptive Overview Decode Recovery

- Share existing bounded frame cache with overview thumbnails, preserving exact seek argument and separate scale identity. Retry only missing frames after partial failure.
- Discard aggregate results if source signature changed during extraction.
- 76 selected media tests passed, including FFmpeg generated video. No batched decoding or Windows UI benchmark.

## RC957 – Frame Cache Resource Integrity

- Bound individual frame cache to 128 entries and 8 MiB payload; generation fence prevents refill after clear. Preserve single-flight and exact seeks.
- Test real FFmpeg overlapping viewport reuse; no batch decode or end-to-end speed claim.

## RC956 – Bounded Media Cache & Timestamp Integrity

- Bound each aggregate preview RAM cache by estimated payload bytes (8 MiB) as well as entry count; prevent in-flight results from repopulating a cleared RAM cache.
- Reuse identical rounded thumbnail timestamps within a request; preserve all requested slots and validate production disk cache against exact timestamps.
- 87 selected media tests passed, including generated FFmpeg media. No full-suite, Qt, Windows, or end-to-end performance measurement.

## RC955 – Canonical Preview Request Identity

- Normalize equivalent media preview requests before memory and disk cache lookup, including defaults and clamped sizes.
- Complete RC910–919 selected regression (51 passed); direct 21 and expanded regression 163 passed. No full suite or Qt/Windows/real-media benchmark.

## RC954 – Waveform Boundary Performance

- Calculate occupied PCM bin boundaries instead of per-sample indices for suitable windows; preserve exact peaks and use overflow-safe fallback.
- 464 distinct selected tests passed; RC910–919 interrupted, not counted. Synthetic peak kernel benchmark only; Qt/Windows/ASR runtime unverified.

## RC953 – Transaction Evidence & Regression Consolidation

- Validate reviewed content, timing and insertion evidence before commit; reject stale or mismatched rows, noninteger timing and karaoke injection.
- 485 selected regression tests passed; 510 distinct tests including direct transaction coverage. Qt/Windows/ASR runtime unverified.

## RC952 – Unified Subtitle Repair & Quality Controller

- Hợp nhất duyệt hỗn hợp, lưu câu thay thế vào checkpoint và kiểm chứng lựa chọn trong giao dịch.
- 26 kiểm thử trực tiếp đạt; hồi quy mở rộng chưa hoàn tất, chưa nghiệm thu Qt/Windows.

## RC951 – Unified Subtitle Review
- Combine pending recovery insertion and explicit alternate text review in one dialog for the ordinary recovery path. Preserve mixed review path and transaction guards.
- 468 selected tests passed; GUI runtime not tested.

## RC949 – Native Boundary Verification & Review Proposals
- Reject sub-millisecond word crossings hidden by rounded timecodes during conflict verification.
- Expose exact-time replacement proposals with original text and explicit review requirement; never mutate cues.
- Show up to three proposals in the existing recovery summary.
- 463 selected regression tests passed (Linux Python 3.13.5).

## RC948 – Verification Projection Quality Gate
- Block affirmative verification when rejected ASR rows may overlap the target; report rejected overlap rows.
- Preserve original cues, budgets and review semantics.
- 459 selected regression tests passed.

## RC947 – Containing Acoustic Verification Context
- Reuse validated in-session verification rows from a fully containing padded context; preserve original decode origin and duration.
- Report containing reuse separately; reject partial overlap.
- 453 selected regression tests passed.

## RC946 – Shared Verification Context & Fault Isolation
- Reuse validated raw recognition rows for identical verification contexts within a session; project independently per target.
- Isolate optional PCM read failures, retain cancellation and inference budgets.
- 451 selected regression tests passed.

## RC945 – Verification Quality & PCM Consolidation
- Read verification PCM once; test signal on the same float buffer.
- Mark conflicting projected results inconclusive even when one has low confidence.
- 449 selected regression tests passed.

## RC944 – Indexed Recognition Conflict Audit

- Index shifted strong conflicts with exact overlap semantics; use bounded heap for report examples.
- 446 selected regression tests passed; synthetic benchmark in reports/rc944_benchmark.json.

## RC943 – End-to-End Recognition Quality Audit

- Add strict content CER preserving case, punctuation and word boundaries to existing recognition benchmark and suite aggregation.
- Extend comparison gate to reject strict CER regression and flag missing comparable evidence.
- 460 selected regression tests passed. See docs/RC943_RECOGNITION_QUALITY_AUDIT_VI.md.

## RC942 – Intelligent Conflict Review Director

- Rank feasible conflicts by distinct alternatives and context cost.
- Report exact/shifted verification matches and review actions; preserve cues.
- 433 selected regression tests passed.

## RC940 – Targeted Acoustic Verification
- Explicit deep recovery now uses remaining budget for at most one alternate raw greedy decode of a surviving content conflict. Review only; no automatic replacement. Selected regression: 427 passed. See docs/RC940_TARGETED_ACOUSTIC_VERIFICATION_VI.md.

## RC939 – Evidence Identity & Cross-Interval Conflict Gate
- Preserve semantic content identity, sort by validated display start, and abstain when shifted strong alternatives conflict. Selected regression: 422 passed. See docs/RC939_EVIDENCE_IDENTITY_CONFLICT_VI.md.

## RC938 – Multi-Hypothesis Conflict Gate
- Aggregate exact-interval alternatives without duplicate voting; abstain when multiple strong alternatives compete. Selected regression: 451 passed, 1 skipped.

## RC937 – Intelligent Content Confidence & Conflict Review
- Preserve validated word evidence during recovery projection; prefer a markedly stronger alternative only for identical displayed intervals, retaining conflict review. Selected regression: 459 passed.

## RC936 – Global Recognition Intelligence & Quality Audit
- Conservative overlap selection in supplemental recovery: preserve native intervals, do not concatenate or clip overlapping hypotheses; report distinct observed content conflicts for review. Selected regression: 407 passed.

## RC935 – Autonomous Recovery Strategy Intelligence
- Reuse validated shortened raw PCM singleton checkpoints in grouped residual recovery before fresh ASR scheduling; preserve original timecodes and unresolved targets. Selected regression: 404 passed.

## RC934 – Autonomous Recovery Execution Controller
- Reuse validated partial singleton evidence after budget admission fails, then replan strictly smaller residual targets under the same budget. Selected regression: 403 passed.

## RC933 – Autonomous Recovery Decision Engine
- Automatic residual action plan and UI summary; no automatic extra decoding. Selected regression: 401 passed.

## RC932 – Unified Recognition State Intelligence
- Exact residual interval partition with observed recovery reasons; expose summary in recovery UI.
- No changes to ASR decisions or stop policy. See docs/RC932_UNIFIED_RECOGNITION_STATE_VI.md.

## RC930 – Global Recovery Optimization
- Raw retry scheduling uses budget-feasible context costs and rechecks residual targets.
- Selected regression: 392 passed; simulated integration baseline comparison.

## RC929 – Unified Acoustic Replay & Budget Controller
- Replay validated shortened raw PCM checkpoints before fresh budget allocation, including zero-budget sessions.
- Selected regression: 389 passed.

## RC928 – Adaptive Raw Context Recovery
- Admit otherwise deferred raw PCM retries using exact-zero outer padding removal, preserving target and actual decoder time origin.
- Selected regression: 388 passed. See docs/RC928_ADAPTIVE_RAW_CONTEXT_RECOVERY_VI.md.

## RC927 – Unified Residual Recovery Director
- Reuse partial trimmed evidence for singleton targets with exhausted budget; complement non-overlapping full-context results without displacing complete cues.
- Selected regression: 386 tests passed. See docs/RC927_UNIFIED_RESIDUAL_RECOVERY_DIRECTOR_VI.md.

## RC926 – Adaptive Residual Context Intelligence
- Retain validated partial trimmed-context links separately from complete replay links; reuse compatible partial evidence when regrouping.
- Register new pointer type for checkpoint management. 382 selected tests passed; synthetic ASR only. See docs/RC926_ADAPTIVE_RESIDUAL_CONTEXT_INTELLIGENCE_VI.md.

## RC925 – Multi-Evidence Residual Intelligence
- Reuse disjoint partial singleton primary/raw checkpoint evidence when regrouping, reject overlapping candidates in the new partial branch, and project new decode only into residual targets.
- 380 selected regression tests passed; synthetic ASR only. See docs/RC925_MULTI_EVIDENCE_RESIDUAL_VI.md.

## RC921 – Exact Raw Replay Termination
- Stop redundant raw inference when completed primary fallback used identical PCM and decoder contract; retain cached raw evidence and unresolved gaps.
- 390 selected regression tests passed. Synthetic replay comparison: 1 to 0 extra calls. See docs/RC921_EXACT_RAW_TERMINATION_VI.md.

## RC920 – Adaptive Recovery Efficiency Controller
- Track fresh raw decode proposal coverage per input audio second, including misses. Advisory efficiency ranking under contention; preserve budgets, existing evidence priority and acceptance gates.
- 369 selected regression tests passed, 1 skipped. See docs/RC920_RECOVERY_EFFICIENCY_VI.md.

## RC919 – Intelligent Recovery Cost Director
- Prioritize strongly cost-dominant same-route optional raw retries under contention, after existing evidence-based ordering. Keep acceptance gates, budgets and deferred work unchanged.
- Add synthetic integration comparison and cost telemetry; 533 selected regression tests passed. See docs/RC919_RECOVERY_COST_DIRECTOR_VI.md.

## RC918 – Indexed Closed-Loop Recovery
- Replace repeated full-transcript raw recovery coverage scans with a task-local incrementally updated interval index. Preserve cue protection, cache and decode limits.
- 340 selected regression tests passed, including two new parity tests. Synthetic coverage microbenchmark only; no real ASR or Windows acceptance. See docs/RC918_CLOSED_LOOP_RECOGNITION_VI.md.

## RC917 – Adaptive Recovery Replay
- Reproject validated raw checkpoint outcomes (including zero gain) into a separate task-local replay ledger. Prefer fresh observations, then comparable replay evidence, then reviewed history; never pool tiers or expand decoding budgets.
- 167 selected regression tests passed, including 3 new RC917 cases. Synthetic ASR only; no Windows Qt or real-model benchmark.

## RC916 – Selective Evidence Routing
- Route two agreeing validated contextual ASR views with at least 50% VAD coverage to existing Chinese CTC omission verification or explicit content-conflict review; skip redundant isolated ASR only in selective mode. No automatic text replacement.
- Add numeric diagnostics and retain fallback for conflicting/weak evidence, missing VAD and deep mode. Correct obsolete RC585 zero-PCM fixture; explicitly test silence precedence.
- 194 selected tests passed, including 8 new RC916 cases. Synthetic engine evidence only; no real ASR or Windows Qt benchmark.

## RC915 – Resumable Recovery Strategy Evidence
- Preserve validated primary acoustic route in checksummed ASR context checkpoints; use it for resumed retry scheduling and reviewed strategy observations. Legacy checkpoint route reconstructed only during existing retry preparation. No extra ASR decode or expanded budget.
- 243 selected tests passed, 1 skipped; 3 new tests. No real ASR model or Windows Qt benchmark.

## RC914 – Direct PCM Chapter Reuse
- Reuse strictly validated compatible RIFF PCM WAV chapters directly in the concat demuxer; fallback for incompatible, trimmed, normalized or ambiguous inputs. Restrict manifest to local file protocol and escape paths.
- Discount verified PCM payloads from full-export disk preflight; report direct chapter count and avoided PCM payload.
- 25 targeted tests and 249 disjoint regression tests passed (274 total); decoded AAC output matched byte-for-byte in a synthetic comparison. No Windows/Qt or real workload timing benchmark.

## RC913 – Verified Preview Sample Integrity
- Bind generated preview MP4 to the source video/audio/music and output file stat identities (device, inode, size, mtime, ctime).
- Recheck the snapshot before offering or playing a sample, including resume after pause; reject stale completion callbacks. Preserve RC912 essential workspace and export configuration.
- 313 selected regression tests passed, including 10 RC913 cases and a real FFmpeg sample. Earlier overlapping run: 68 passed. Broader media suite timed out; no full-suite or Windows Qt acceptance claimed.

## RC912 – Essential Media Workspace & Strategy Evidence Separation
- Remove composer-specific Timeline, thumbnail/waveform requests, viewport controls, panel visibility toolbar, Preview mode chips, separate restart/skip/stop/external/rate controls. Do not remove the independent Video & Lồng tiếng editor Timeline or shared media helpers.
- Reuse `studio_preview_icon` and `preview_transport_style`; one player/surface for embedded and fullscreen playback, click to play/pause, double-click for fullscreen, audio-only status; hide controls not applicable to the selected media.
- Preset combo, source-aspect Preview by default, output frame/layout controls in export settings, collapsed advanced options on first RC912 launch. One sample button replays an existing revision-valid sample or queues a new one; optional source inspection in settings menu; show final-result button only after output exists.
- Separate task-local raw recovery attempts from reviewed positive-selected historical observations; history may reorder only at cold start, with at least two distinct reviewed observations per comparable route, and never override live evidence. Preserve decode budgets and user-review gates.
- 311 selected regression tests + 38 media/FFmpeg tests passed; 10 new RC912 test cases. Prior composer UI assertions updated for deliberate removal. No Windows Qt or actual ASR model benchmark in this environment. See docs/RC912_ESSENTIAL_MEDIA_WORKSPACE_VI.md.

## RC894 – Adaptive Raw Recovery Director
- Cache-first raw evidence, conditional acoustic ranking, exact per-stage proposal coverage and review summary. 240 selected tests passed. See docs/RC894_ADAPTIVE_RAW_RECOVERY_VI.md for limitations.

## RC893 – Independent Preview Monitoring
- Add preview-only volume, mute and playback speed controls; preserve muted source video and export options.
- 194 selected regression tests passed; Qt/Windows acceptance pending.

## RC892 – Compact Composer Workflow
- Compact source headers and native file icons; remove redundant visible preset selector and use two-column preset buttons.
- Replace three stacked export boxes with a compact action bar, keep status visible independently, distinguish sample playback from final output.
- Validate sample path and revision before enabling or playing. Synchronize package version metadata.
- 156 selected tests passed; Qt/Windows visual acceptance pending.

## RC890 – Raw Residual Admission
- Validate each remaining raw-retry target independently before cached or fresh evidence projection; exclude exact digital silence without claiming coverage.
- Three new cases; 333 selected tests passed.

## RC889 – Compact Composer Transport
- Consolidate play/pause; remove redundant reload, gate transport by source state. Compact source lists and output area. Correct release metadata. 165 selected tests passed; Qt acceptance pending.

## RC887 – Recovery Budget Renewal

- Renew bounded recovery sessions without discarding confirmed reviewed target windows.
- Preserve unfinished windows for retry; validate cumulative history and migrate RC886 checkpoints.
- Explicit retry resets reviewed history as well as empty/stop evidence.
- Selected regression: 289 passed (7 new). No real model or Windows Qt validation.

## RC886 – Recovery Checkpoint Integrity

- Separate scheduled windows from worker-confirmed completed attempts in reviewed checkpoints.
- Keep unfinished windows eligible after restart; ignore legacy reviewed checkpoints without verified completion evidence.
- Start a fresh bounded session when the restored budget is exhausted; distinguish incomplete recovery from no progress.
- Selected regression: 209 passed. No real ASR model or Windows Qt validation.

## RC885 – Shared Karaoke Clock & Color

- Share weighted karaoke timing with the inward-quantized ASS clock; plain text fallback for insufficient centiseconds.
- Match ASS karaoke onset and spoken/unspoken color semantics to Preview; avoid splitting UTF-16 surrogate pairs in sweep approximation.
- Selected regression: 292 passed; additional FFmpeg color test passed. Qt/Windows and real speech not verified.

## RC884 – Caption Render Integrity

- Match regular ASS font weight in live preview, design dialog and Qt text measurement.
- Share inward centisecond quantization for ASS export and preview motion.
- Selected regression: 180 passed, including real FFmpeg short-motion parity. Wider run timed out; Qt/Windows not verified.

## RC883 – Shared Display Geometry

- Use active native display geometry for static design and live blur with decoded image fallback.
- Share aspect-adaptive bounded blur thumbnail sizing.
- Verify non-square-pixel framing with real FFmpeg: 10 cases.
- Selected regression: 174 passed; Qt/Windows runtime not verified.

## RC882 – Shared Framing & Preview Resolution

- Share crop anchor policy between FFmpeg and preview geometry.
- Preserve original decoded aspect for static design thumbnails.
- Remember portrait resolution when toggling source framing within the session.
- Selected regression: 144 passed, including 22 FFmpeg pixel comparisons; Qt/Windows runtime not verified.

## RC881 – Shared Workspace Layout Integrity

- Shared strict splitter validation across composer and video editor; retain legacy settings formats.
- Restore full composer layout when both side panels reopen.
- Safe startup ignores persisted splitter sizes; composer initializes visibility without rewriting stored preferences.
- Selected regression: 170 passed; Qt/Windows runtime not verified.

## RC880 – Persistent Splitter & Preview Result Integrity

- Validate and persist full composer splitter sizes, reset independently of export settings.
- Ignore obsolete sample completion before updating active sample metadata.
- Selected regression: 112 passed; Qt/Windows runtime not verified.

## RC879 – Persistent Composer Workspace & Preview Integrity

- Persist composer panel and preview display preferences; reset layout independently of export settings.
- Stop outdated sample playback on composition changes; clear stale active preview paths.
- Selected regression: 131 passed; Qt/Windows runtime not verified.

## RC878 – Composer Workspace & Recovery Convergence

- Preview-first splitter, scrollable source panel and independent source/config/export visibility controls.
- Advanced compression options grouped together; compact transport and reorder controls.
- Reset external preview path on mode change; expose bounded content-review stopping reasons.
- Selected regression: 147 passed; Qt runtime, Windows DPI and real-model benchmarks not verified.

## RC877 — CTC Evidence and Recovery State Integrity

- Validate cached CTC bounds against exact PCM window and integer millisecond contract.
- Reject invalid cached evidence and recompute on subsequent attempts.
- Report row-level rate and budget deferrals for precise timing.
- Selected regression: 207 passed; no real-model or Windows acceptance.

## RC876 – Adaptive Alignment Resolution
- Per-cue CTC outcome reporting, strict integer bounds and post-speaker-guard reconciliation.
- 291 selected tests passed; see docs/RC876_ALIGNMENT_RESOLUTION_VI.md.

## RC875 – Shared Alignment Search Evidence

- Carry validated same-text ASR boundary hints from selective and contextual recovery into bounded precise CTC search margins. Preserve original identity, neighbor guards and budget accounting. No direct timestamp replacement.
- 281 selected tests passed; real-model and Windows acceptance pending.

## RC874 – Intelligent Recovery Decision Engine

- Share content/timing comparison across selective recovery and contextual coverage; defer large timing conflicts instead of applying a stronger same-text retry.
- Reuse two agreeing contextual views for selective content review; check internal timing agreement in gaps and omission proposals. Route uniquely matched timing-review candidates into existing budgeted precise CTC selection; keep unresolved candidates in diagnostics.
- 319 selected tests passed; no real-model or Windows benchmark.

## RC873 – Confirmation-Aware Recognition Budget

- Standard selective gap recovery checks two-view feasibility against local and shared budgets, using exact cache evidence before deferring. High-recall paths are unchanged. Lazy Sherpa gap verification avoids loading a model before its first admitted inference.
- 222 selected tests passed; no real-model or Windows benchmark.

## RC872 – Unified Recognition Budget

- Share actual optional inference limits across retry, gap Whisper and gap Sherpa verification. Reserve audio feasibility for two-pass recovery; skip candidates that cannot fit. Do not commit unverified additions on denial or cache incomplete gap stages.
- Add telemetry and four regression cases. Repair legacy confidence test fixture (malformed word evidence already failed on RC871). 311 selected tests passed. No real-model or Windows benchmark.

## RC871 – System Audit & Benchmark Readiness

- Extend existing acceptance suite with corpus preflight and per-clip telemetry medians. Missing observations remain unknown; counters may overlap and are not summed.
- Document recognition execution branches, consolidation priorities and baseline protocol. 446 selected regression tests passed in Linux/Python 3.13; real model and Windows acceptance pending. No recognition algorithm change.

## RC870 – Spectral Background Boundary Guard

- Extend the existing stationary background veto to narrowband tones with gain changes up to 2.5x. Use 20 ms Hann-window FFTs only for the ambiguous 1.5–2.5x range.
- 245 selected tests passed, including six new synthetic cases. No real speech benchmark.

## RC869 – Background-Aware Boundary Guard

- Veto head/tail extensions when stable adjacent outside-VAD AC energy is comparable to the extension. Preserve unresolved regions and expose veto counters.
- Bound reference to 200 ms, exclude neighbouring cues and VAD islands. No extra model inference.
- 346 selected tests passed, six new cases. No real ASR or Windows benchmark.

## RC868 – AC-Aware Speech Boundary Correction

- Require AC RMS (standard deviation) instead of uncentered RMS for PCM onset and extension evidence. Reject DC and stuck samples while preserving sufficiently varying biased audio.
- Apply the same evidence rule to final timing audit via shared refinement; no extra model inference.
- 355 selected tests passed (11 new cases); legacy positive synthetic speech fixtures updated to varying PCM. No real ASR or Windows benchmark.

## RC867 – Source-Supported Long Tail Correction

- Extend 321–800 ms tails only with matching outer ASR and VAD ends, original cue onset agreement, continuous PCM and isolated speech.
- Keep the extension no longer than the current cue; retain unresolved cases.
- 329 selected tests passed (7 new cases); synthetic PCM, no real ASR or Windows benchmark.

## RC866 – VAD-Supported Long Onset Correction

- Correct 551–1500 ms exact-zero prefixes only with sustained PCM and isolated VAD onset/end agreement.
- Preserve unresolved cases with ambiguous tail, weak prefix or missing VAD; expose correction counts and milliseconds.
- 322 selected tests passed, six new cases; no real ASR or Windows benchmark.

## RC865 – Dual Boundary Timing Integrity

- Check segment boundaries independently of native word boundaries in shared recovery consensus.
- Normalize Unicode NFC for recovery text matching, reject empty lexical evidence and invalid chronological groups.
- 303 selected tests passed; seven new cases. No real ASR or Windows GUI benchmark.

## RC864 – Shared Internal Timing Consensus

- Apply shared internal timing agreement to selective gap recovery and partial confirmation.
- Reject inconsistent normalized text and malformed word evidence before comparing boundaries.
- 302 selected tests passed; actual ASR and Windows GUI not benchmarked.

## RC863 – Internal Timing Consensus

- Check shared normalized text boundaries in two-pass gap recovery, including internal word timings.
- Reject disagreements exceeding 350 ms; allow different segmentation where internal boundaries cannot be compared.
- 326 selected tests passed; no real ASR or Windows GUI benchmark.

## RC862 – Initial Speech Island Context Recovery

- Preserve original VAD island context for short residuals adjacent to pre-existing cues.
- Use conservative occupied sample bounds and sample-relative projection.
- 308 selected tests passed; no real ASR or Windows GUI benchmark.

## RC861 – Context-Aware Short Residual Recovery

- Add bounded context and target-only word projection for short residual gaps.
- Charge actual context against ASR budget; preserve existing cues.
- 325 selected tests passed; no real ASR or Windows GUI benchmark.

## RC860 – Residual Gap Recognition

- Subtract accepted cue coverage from pending gap windows in PCM sample coordinates before ASR.
- Preserve candidate and inference budgets for residual fragments.
- 304 selected tests passed; no real ASR or Windows GUI benchmark.

## RC859 – Overlap-Safe Gap Recognition

- Recover gaps on exact PCM sample boundaries, reject out-of-window segments, prevent overlapping recovered cues, skip fully covered candidates.
- 308 selected tests passed; no real ASR or Windows GUI benchmark.

# RC858 — Recovery Evidence Consolidation

- Validate both legacy gap recovery passes; skip second pass when first evidence is invalid.
- Reject partial native word projections in adaptive retries.
- 242 selected tests passed (14 new).

# RC857 — Speech-First word evidence integrity

- Validate native word evidence before projecting or reusing Speech-First rows.
- Preserve segment text and bounds when word evidence is invalid; no extra inference on structurally readable checkpoints.
- 223 selected tests passed.

# RC856 — Auto-language silence guard

- Apply optional exact-zero review before auto-language inference or cache reuse.
- Validate PCM format and window bounds before checkpoint use; report skipped windows.
- 232 selected tests passed.

# RC855 — Primary recognition silence guard

- Preserve low-amplitude PCM and incomplete evidence in primary ASR filtering.
- Reuse shared exact-zero verification; 225 selected tests passed.

## RC854 — Conservative PCM Silence Bounds

- Preserve fractional boundary samples in shared digital silence checks, reject unsupported channels and out-of-source intervals.
- 245 selected tests passed; six new cases.

## RC853 — Existing Cue Silence Guard

- Detect exact-zero PCM in existing cue cores during selective coverage audit, preserve cues for review, skip redundant ASR and remove false confident deferral.
- 211 selected tests passed, including five new cases.

## RC852 — Context-Aware Silence Verification

- Apply conservative exact-zero PCM review to the original cue rather than its expanded context, including shared checkpoint hits.
- Preserve ordinary review and nonzero signals, avoid inference on silent target cores; 218 selected tests passed.

## RC851 — Silence-Aware Shared Recognition Evidence

- Respect exact-silence review policy even on lexical checkpoint hits; preserve ordinary review cache reuse and avoid extra inference.
- 197 selected tests passed; no real ASR or Windows GUI benchmark.

## RC850 — PCM Recovery Reuse

- Avoid PCM reads for fully covered gap windows and reuse exact overlapping PCM across adjacent windows.
- Report physical reads separately from logical scan work; retain existing VAD policy.
- 208 selected tests passed; no real ASR or Windows GUI benchmark.

## RC849 – Overlap-Aware Speech Recovery

- Reuse positive VAD evidence from the preceding overlapping gap-scan core; skip fully covered tail cores and restrict alternate scanning to uncovered regions.
- 226 selected tests passed. No real-model benchmark or GUI changes.

## RC848 – Quiet Speech Discovery Reliability

- Repair undefined quiet-island threshold in Speech-First and gap discovery; use AC energy and absolute RMS guards.
- Preserve VAD confirmation and budgets; 207 selected tests passed, no real ASR or Windows benchmark.

## RC847 – Noise-Aware Local Speech Enhancement

- Combine stationary noise attenuation with bounded local gain only when quiet AC RMS exceeds three times the estimated residual floor. Preserve global gain routing and sample count.
- Update affected recovery cache epochs. 188 selected tests passed; synthetic signal only, no real ASR or Windows benchmark.

## RC846 – Adaptive Stationary Noise Suppression

- Bounded broadband noise reference and conservative overlap-add spectral attenuation for alternate recovery ASR.
- Preserve sample length and original audio; update affected cache epochs.
- 230 selected tests passed. Synthetic SNR +2.46 dB, no real speech or Windows benchmark.

## RC845 – Sustained Quiet Speech Enhancement

- Use 100 ms blocks, minimum 300 ms quiet variation, internal 50 ms fades, bounded 2x local gain; preserve other samples.
- Invalidate affected recovery cache epochs. 235 selected tests passed; no real ASR benchmark.

## RC844 – Comparable Speech Recognition Benchmark

- Record matched reference cue identities and prevent P95 comparisons across different matched subsets.
- Use the same boundary scorer for cross-version benchmark runs; strict production gate requires subset evidence.
- 200 selected tests passed; no real-model benchmark or GUI changes.

## RC843 – Adaptive Local Acoustic Evidence

- Overlapping and end-anchored acoustic comparison windows; detect substantial relative local gain changes.
- 187 selected tests passed; no real-model benchmark.

## RC842 – Local Acoustic Recovery Director

- Detect local waveform changes masked by loud context; treat global polarity inversion as equivalent.
- Preserve existing inference budgets and checkpoint behavior.
- 175 selected tests passed; no real ASR or Windows benchmark.

## RC841 – Selective Speech Evidence Guard

- Reject malformed, overlapping and out-of-cue words before confident deferral.
- Route malformed supplied word evidence through existing suspicious-row retry policy. Preserve absent-word compatibility.
- 192 selected tests passed; no real ASR or Windows benchmark.

## RC840 – Coverage Evidence Integrity

- Validate native word evidence before accepting coverage agreement and contextual projections.
- Reject malformed coverage checkpoints; retain segment-only evidence and valid cache reuse.
- 136 selected tests passed; no real ASR or Windows GUI benchmark.

# RC839 – Unified Native Word Evidence

- Share native word validation across primary word bounds, precise splitting and Speech-First reconstruction. Preserve original segments when evidence is invalid.
- 119 selected tests passed; no real speech benchmark or Windows certification.

# RC838 – Consistent Word Alignment Evidence

- Reject overlapping native word intervals in exact and near alignment and shared cue evidence.
- Simple word alignment rejects ambiguous repetitions, invalid intervals and gaps over 650 ms.
- 88 selected tests passed; no real model or Windows validation.

# RC837 – Unified Speech Boundary Precision

- Shared guarded digital-tail trim and final audit, 1560 ms bounded lookback.
- 84 selected tests passed; real speech and Windows validation pending.

# RC836 – Acoustic Evidence Fusion

- Detect exact-zero runs across RMS windows before extending cue boundaries.
- Carry explicit unresolved boundary evidence into budgeted CTC selection.
- 77 selected tests passed; real-speech and Windows verification pending.

# RC835 – Source-Supported Precision Alignment

- Preserve original external ASR segment boundaries through word splitting and Speech-First reconstruction. Attach compatible source-edge evidence to cleaned cues; discard ambiguous evidence after nested text merge.
- Allow bounded PCM/VAD-supported head and tail extension up to 320 ms only where the original segment supports the full extension. Ordinary limits stay at 160 ms. No new ASR model, no extra inference, no internal split expansion based on the parent envelope.
- 93 selected regression tests passed; synthetic PCM only, no real ASR or Windows certification.

# RC834 – Batch Speech Timing Guard

- Persistent source-bound timing evidence and shared pre-TTS audit in automatic production; warnings logged, invalid timing rejected.
- No new ASR model or forced alignment; selected regression only.

# RC832 – Intelligent Speech Alignment Engine

- Conservative late-onset recovery using PCM/VAD and neighbour guards.
- 41 targeted regression tests passed; real speech and Windows acceptance pending.

## RC831 – Speech Timing Audit Coverage
- Report skipped invalid, overlapping, karaoke and empty cues, incomplete PCM reads and absent VAD evidence. Partial audits preserve earlier warnings; no automatic subtitle or inference changes.
- Selected regression tests only; real ASR and Windows GUI acceptance pending.

## RC830 – Speech Timing Intelligence Pro
- Read-only final PCM/VAD timing audit after alignment and recovery; report remaining candidate and unresolved edges rather than stale pre-CTC warnings. Preserve prior warnings if audit unavailable. No new inference or subtitle changes.
- 88 selected tests passed; real speech and Windows acceptance pending.

## RC829 – Precision Acoustic Alignment
- CTC uses chronological neighbours, protects nested overlaps and karaoke, and retains display order. Prioritize flagged large PCM onset and VAD tail discrepancies with adaptive CTC margins (up to 1500/1200 ms) and reserve the expanded context in the existing verification ledger. Ordinary CTC remains bounded to 500 ms. Only the existing Chinese CTC model supports this path. Large exact-zero prefixes are reported rather than automatically trimmed beyond 550 ms.
- 130 selected tests passed. Synthetic PCM and mock CTC; real-model, Windows GUI and full-suite acceptance pending. No dependency changes; RC827 preview/export retained.

## RC828 – Speech Boundary Guard
- Protect chronological neighbours and nested overlaps independently of display order; clip VAD spans to PCM bounds. Enforce tail budget at sample precision and inspect final partial energy blocks. Protect karaoke and blank cues from digital-tail trimming.
- 76 selected tests passed; real ASR and Windows GUI acceptance remain outstanding. RC827 preview/export unchanged.

## RC827 – Precision Speech Timing & Unified Preview
- Replace legacy onset-only energy heuristic with bounded exact-zero prefix verification; preserve quiet nonzero syllables. Support short trailing boundary estimates (max 160 ms) using existing isolated VAD islands and continuous PCM energy, never cross adjacent cues. Longer/ambiguous tails remain unresolved and are reported. No new inference model or guarantee of lexical alignment.
- Reject overlapping native word intervals when deriving subtitle edges or splitting ASR segments. Keep legacy fast mode, optional Chinese CTC and digital-tail trim in precise mode.
- Apply complete frame settings before explicit live-preview refresh; synchronize selected cue positioning, save/restore frame size, fit and global font size. Both main video workspace and composer use a throttled low-resolution blurred backdrop from the existing video sink. Approximation only, not pixel-identical FFmpeg output.
- Reflow Export into two responsive groups with a persistent disclosure control, leaving existing export actions intact.
- 156 selected regression tests passed; broader run timed out before completion. Qt/PySide6 unavailable, so GUI runtime, Windows DPI and real ASR benchmark remain unverified.

## RC826 – Unified Adaptive Inference Engine
- Share native word evidence validation between packed recognition, deep recovery and cue content review. Segment-only evidence remains supported; content review may lack probability.
- Reject structurally inconsistent deep context evidence before saving and before reusing existing context checkpoints. Valid context checkpoints remain reusable; malformed contexts can be retried within existing budget.
- 201 targeted regression tests passed, 1 skipped. No new dependencies or real-model performance claim.

## RC825 – Intelligent Inference Director
- Validate supplied word timing, probability and text consistency before accepting packed recovery evidence; preserve segment-only results.
- Do not serialize inconsistent word evidence into packed decode caches. Version packed and projected-region cache keys to avoid trusting old projections.
- Preserve recovery eligibility for rejected regions and existing decode budgets. No real-model throughput claim.

## RC824 – Adaptive Acoustic Recovery Director
- Stop advisory spectral ranking once a group reaches the maximum possible score; unchanged ranking order and budget policy. Explicit cancellation check after ranking each group.
- Avoid normalized waveform comparison when the original and enhanced view are the same object.
- 322 targeted tests passed, one Qt test skipped. Synthetic PCM ranking benchmark only; no real-model accuracy or throughput claim.

## RC823 – Intelligent Acoustic Strategy
- Deep recovery validates supplied word timing, probability and text consistency before accepting whole-segment projections. Invalid evidence remains unresolved; valid segment-only evidence remains supported.
- Avoid waveform-distinctness computation when the remaining sequential decode budget cannot admit another context. Raw checkpoint lookup remains unchanged and no new inference is skipped beyond existing admission rules.
- 276 targeted tests passed; one Qt test skipped. No real-model or Windows benchmark.

## RC822 – Adaptive Recognition Orchestrator
- Automatic completion may process up to three priority content review groups after the initial explicit confirmation, each bounded by the existing 32-cue / 120-second context-inclusive planning limit.
- Continue only when the remaining eligible count strictly decreases and subtitle state, speech spans and locks stay unchanged. Stop after changed state, no progress or budget exhaustion; keep existing modal review and incomplete-result protection.
- Guard duplicate stage callbacks; show group progress and accumulate elapsed time across completed groups. No changes to ASR inference, evidence epoch or raw checkpoints.
- 238 targeted tests passed; 1 Qt test skipped (PySide6 unavailable). See report for limitations.

## RC821 – Adaptive Recognition Strategy
- Priority review skips new inference only for an entire exactly-zero PCM window (including context); emits unknown evidence, not a fabricated ASR checkpoint. Existing valid decode checkpoints retain priority; other recognition modes unchanged.
- Validate supplied word timing/text even inside fully contained segments. Reject invalid segment timestamps before filtering; do not certify inconsistent evidence.
- Reject duplicate or foreign chunk callbacks before success or pruning. Avoid redundant raw-text assembly on context-aware review.
- Bump content evidence epoch so old review classifications cannot bypass stricter validation. Raw ASR checkpoints retain their existing format.
- 166 targeted tests passed; real-model, Windows and full-suite acceptance remain outstanding.

## RC820 – Autonomous Recognition Intelligence
- Rank content review in chronological order, retaining original row IDs. Reordering the table no longer changes priority for distinct eligible intervals.
- Reject incomplete ASR review batches at the worker boundary before success/pruning; guard UI callbacks against advancing on partial results, preserving available evidence.
- 157 targeted tests passed. No automatic budget extension or real-model/Windows benchmark.

## RC819 – Adaptive Acoustic Decision Intelligence
- Keep original subtitle row identities while calculating chronological context for unordered cues; preserve compatible evidence through row reorder.
- Include full context window in bounded review audio budget; report target and maximum input separately. Explicit full review remains uncapped except by source duration plus end padding.
- 154 targeted tests passed; no real-model/Windows acceptance. More cues may be deferred per bounded batch.

## RC818 – Unified Recognition Quality Director
- Reopen bounded content review on explicit pipeline resume; preserve valid cue evidence and per-session limits.
- Report all eligible unreviewed cues, not just the next selected batch.
- Exclude unassigned placeholder cues from acoustic boundary hints.
- 95 targeted tests passed; no real-model or Windows acceptance.

## RC817 – Comprehensive Recognition Intelligence (recovery history correctness)
- Offer fresh/resume choice whenever current snapshot has pipeline stages, stop evidence or empty-attempt history, even if reopening recovery removes the last completed stage.
- Preserve pending retiming across checkpoint restore after reopening recovery.
- Block manual recovery dispatch when persistent evidence reset fails; show write error.
- 104 targeted tests passed (11 new cases). No real-model or Windows acceptance.

## RC816 – Intelligent Recognition Convergence
- Require explicit zero-deferral stage reports without warnings, including the requested independent verifier, before persisting negative scheduling evidence.
- Reset current snapshot stop and empty-attempt records when explicitly starting a fresh completion pipeline; preserve ASR decode checkpoints and other snapshots.
- Invalidate legacy negative scheduling evidence because old reports could be incomplete. Unresolved gaps stay visible.
- 106 targeted tests passed, including 15 new cases. No real-model or Windows acceptance.

## RC815 – Evidence-Guided ASR Intelligence
- Reproject valid raw PCM checkpoint evidence when the primary deep recovery context cannot be admitted to the decode budget. No new inference on this fallback.
- Preserve primary priority, existing validators and unresolved-gap accounting; report cache-only fallback separately.
- 114 targeted tests passed, including 8 new tests. No real-model or Windows acceptance.

## RC814 – Acoustic Recovery Intelligence
- Skip new raw-view inference only when every residual target is exact zero PCM; preserve mixed contexts, cached results and remaining-gap reporting.
- Display skipped silent residual count and duration in recovery summary.
- 124 targeted tests passed; no real-model or Windows acceptance.

## RC813 – Adaptive Recovery Decision Engine
- Binary search affordable recovery prefix; preserve grouping and decode budget decisions.
- Reuse accepted timed rows for deep residual planning.
- 104 targeted tests passed; synthetic planner benchmark only.

## RC812 – Precision Recovery Intelligence
- Skip insertion comparisons on conflicting or identical normalized hypotheses; reuse up to 32 comparisons per interval. Preserve all existing evidence and ASR calls.
- Reject checkpoint writes after cancellation at generator exhaustion.
- Targeted regression: 109 passed; no Windows or real-model benchmark.

## RC811 – Adaptive Recognition Execution
- Bounded multi-window raw PCM LRU (4 MiB, 32 entries), preserving reader identities and inference decisions.
- Cancellation during exact-zero PCM scans; coverage wall time and cache peak telemetry.
- Targeted regression: 70 passed. No end-to-end AI benchmark or Windows acceptance yet.

## RC810 – Shared Acoustic Intelligence
- Cancellable per-key single-flight VAD evidence cache; revalidate input and runtime after admission.
- Preserve independent recovery and VAD settings. Targeted regression: 48 passed.

## RC809 – Unified Media Processing Intelligence
- Shared cancellable Timeline FFmpeg admission for frame and waveform extraction; up to two slots when idle, one when foreground busy. Existing running processes are not preempted.
- Existing shared PCM cache retained; no ASR algorithm changes.
- Targeted regression: 33 passed. See reports/RC809_MEDIA_EXECUTION.md.

## RC808 – Intelligent Media Execution
- Cancel obsolete viewport extraction immediately on pan, zoom, resize and duration changes; preserve overview work and debounce new requests.
- Single-flight bounded memory cache for complete overview thumbnails, with source identity invalidation.
- Targeted regression results in reports/RC808_INTELLIGENT_MEDIA_EXECUTION.md.

## RC807 – Foreground Resource Intelligence
- Foreground-aware background thread budget, critical-RAM idle reclamation without history, accurate sequential hardlink accounting.
- Expanded targeted regression: 86 passed; Windows and real workload acceptance pending. See reports/RC807_FOREGROUND_RESOURCE_INTELLIGENCE.md.

## RC806 – Adaptive Performance Intelligence
- Single-pass cache copy and SHA-256; job-local source probe reuse; disk preflight after music allocation; hardlink-aware cleanup accounting.
- 22 distinct targeted tests passed in two overlapping runs; wider regression timed out. Windows and real workload acceptance pending. See reports/RC806_ADAPTIVE_PERFORMANCE.md.

## RC796 – Long Audio Processing Intelligence
- Feed normalized WAV chapters directly through FFconcat to one AAC encoder; remove full merged PCM copy.
- Shared PCM/WAV cache budget; 18 targeted tests passed.

## RC795 – Intelligent Media Recovery
- Persistent verified normalized audio chapter cache, cancellation-aware copies and reuse of completed chapters and visual segments after interrupted mux.
- Final targeted regression: 16 passed; Windows and long-duration acceptance pending.

## RC793 – Budget-aware Encoding
- Skip unnecessary baseline SSIM when sample already meets bitrate budget; size-only cache cannot satisfy quality comparisons.
- 23 targeted tests passed; Windows acceptance pending.

## RC792 – Intelligent Encoding Director
- Shared bitrate and CRF sample measurements; unchanged quality gates.
- 26 targeted tests passed; Windows acceptance pending.

## RC791 – Adaptive Compression Director
- Reuse exact sample measurements, separate cadence protocols, preserve reference mtime on cache hits.
- 19 regression tests and 34 overlapping logic tests passed; Windows acceptance pending.

## RC788 – Smart Media Optimization
- Optional soft output target, bitrate budget, quality-gated ABR/CRF fallback and measured output status.
- 30 final targeted tests passed; 33 prior legacy regression tests passed; Windows Qt acceptance pending.

## RC787 – Unified Composition Director
- Portrait guide-aware snapping, safe-position alignment and shared undo/redo for visual font edits.
- 111 targeted tests passed; Windows Qt acceptance pending.

## RC786 – Intelligent Composition Control
- Shared portrait safe-area presets and opt-out of automatic font reduction, with local UI preferences and export snapshots.
- 87 targeted and 34 export regression tests passed; Windows Qt acceptance pending.

## RC783 – Professional Visual Control
- Shared portrait caption auto-fit with per-event ASS font size; synchronized static and live Preview.
- 63 targeted tests passed, including FFmpeg rendered pixel bounds. Windows Qt acceptance pending.

## RC782 – Precision Visual Editor
- Shared portrait horizontal caption wrapping and safe-area estimates across Preview and ASS, preserving karaoke tokens.
- Corrected portrait Mixer audition framing and autonomous caption checkpoint identity.
- 167 targeted tests passed; Windows Qt acceptance pending.

## RC781 – Integrated Video Preview
- Main Preview follows selected output frame during playback using one clipped Qt graphics video surface; shared contain/crop geometry for both workspaces.
- Existing live caption overlay uses portrait position, scale, motion and safe guide. Live blurred background approximated with black bars; render sample remains authoritative.
- 115 targeted tests passed, 1 Qt startup test skipped; actual Qt playback and Windows acceptance pending.

## RC780 – Unified Portrait Editor
- Synchronize drag and numeric caption positions; reset; current, selected and all caption scopes with stale-source/table protection. Preserve source dimensions.
- Static composition preview only; Windows Qt acceptance and continuous playback remain pending.

## RC778 – Adaptive Frame Intelligence
- Opt-in cycle-wide lower FPS comparison against original cadence, with verified frame count and conservative SSIM/size gate.
- 45 targeted tests passed; Windows Qt, joint compression and target bitrate pending.

## RC777 – Smart Live Preview
- On-demand decoded-frame layout preview for both video workspaces, shared crop geometry and portrait caption guides.
- Static frame only; Windows Qt validation pending.

## RC774 – Intelligent Vertical Video
- Shared manual crop anchors and low-resolution blurred background for both video workflows.
- Targeted FFmpeg regression; full regression and Windows Qt pending.

## RC772 – Unified Live Speaker Review
- Live single-cue role and TTS assignment, table confirmation status, direct role dropdown and custom role creation; save without closing.
- Report role column, selected/unlocked batch and current-cue assignment, scoped retry only in report, live audition and refreshed counts.
- Compact acoustic, visual, contextual and combined review actions; inline identity sample confirmation and readiness validation. Generic voice groups cannot serve as identity anchors.
- Targeted speaker regression; Windows Qt and production audio pending.

## RC771 – Modern Smart Composer Workspace
- Three-panel composer, compact source controls, preview source selector, fixed export footer, source metadata and revision-aware estimates, local save/load profile.
- 58 targeted tests passed in two groups; Qt Windows and full regression pending.

## RC770 – Smart Codec Intelligence
- Opt-in cycle-wide H.264/H.265 sample comparison; conservative quality gate and fallback.
- 52 tests passed in separate groups; combined run timed out.

## RC769 – Adaptive Media Intelligence
- Multi-window quality gate with early rejection and per-window diagnostics.

## RC768 – Intelligent Compression Engine

Opt-in bounded sample SSIM comparison and conservative CRF selection in long-video composer. 37 targeted tests passed; production footage and Windows UI pending.

## RC767 – Intelligent Composer Workspace

- Two-panel composer, lazy preview, queue-aware playback release, separate sample and export result.
- 29 targeted tests passed; actual Windows Qt playback pending.

## RC766 – Intelligent Long Video Production

Ghép nhiều audio theo thứ tự chương, chuẩn hóa PCM theo từng chương, mã hóa AAC một lần, kiểm tra dung lượng tạm và bảo vệ tất cả nguồn. 34 kiểm thử đạt.

## RC765 – Smart Long Video Composer

Thay trang Tạo giọng độc lập bằng Ghép video & audio cho truyện dài. Mã hóa một chu kỳ và lặp video bằng stream copy; cấu hình nén, xem thử, ước tính dung lượng, kiểm chứng thời lượng và chống ghi đè. 86 kiểm thử đạt, gồm 17 kiểm thử mới. Chưa nghiệm thu Windows 11 và toàn bộ hệ thống.

## RC764 – Adaptive Speaker Recovery

Kiểm chứng khả năng đối chứng PCM trước suy luận embedding; bỏ qua bộ mẫu không đủ độc lập. 328 kiểm thử đạt, 1 bỏ qua.

## RC763 – Intelligent Speaker Profile

Đối chứng giọng cạnh tranh theo khoảng cách giữa vùng VAD thực tế, không chỉ thời điểm bắt đầu câu. 318 kiểm thử đạt, 1 bỏ qua.

## RC762 – Adaptive Speaker Evidence

Dùng chung bộ ghi nhớ SHA-256 RC756 cho cache kết quả Sherpa và embedding; giữ nguyên khóa theo nội dung, kiểm tra nguồn thay đổi và fallback full hash. 300 kiểm thử đạt, 1 bỏ qua.

## RC761 – Selective Diagnostic Memory

Giữ chẩn đoán cục bộ cho câu không đổi khi chỉnh sửa phụ đề; loại bỏ bằng chứng phụ thuộc ngữ cảnh khi snapshot thay đổi. 257 kiểm thử đạt, 1 bỏ qua.

## RC760 – Character Intelligence / Persistent Diagnostics

Lưu và phục hồi chẩn đoán phân vai qua phiên video, kiểm chứng chữ ký nguồn, khóa nội dung/timecode và nhãn. 269 kiểm thử đạt, 1 bỏ qua.

## RC759 – Speaker Recovery Priority

Ưu tiên cửa sổ đối chứng có nhiều câu đủ điều kiện, giữ nguyên ngân sách và điều kiện chấp nhận; kiểm chứng điểm hỗ trợ và hủy tác vụ. 353 kiểm thử đạt, 1 bỏ qua.

## RC758 – Actionable Speaker Review Workspace

Báo cáo phân vai có bộ lọc, tìm kiếm, chọn hàng loạt, nghe nguồn, duyệt vai và kiểm tra lại có chọn lọc; giữ chẩn đoán không bị thay đổi sau retry. Thu gọn chiều cao nút Phục hồi phiên. 51 kiểm thử mục tiêu đạt; chưa nghiệm thu Qt/Windows.

## RC757 – Autonomous Recognition

Kiểm chứng toàn bộ cửa sổ PCM trước khi bỏ qua im lặng; từ chối timecode không hợp lệ trong bằng chứng dừng phục hồi. 150 kiểm thử mục tiêu đạt.

## RC756 – Deep System Optimization

Điều phối tính SHA-256 đồng thời theo nguồn trong cùng tiến trình, giữ kiểm chứng thay đổi và hủy tác vụ. 122 kiểm thử mục tiêu đạt.

## RC755 – Production Validation

Kiểm chứng JUnit nghiêm ngặt, schema 8; sửa kỳ vọng schema cũ trong kiểm thử RC199. Hồi quy toàn bộ trước sửa: 6125 đạt, 1 lỗi, 12 bỏ qua; kiểm tra lại mục tiêu: 77 đạt. Chưa nghiệm thu toàn bộ bản cuối.

## RC754 – Professional Workspace

Tinh giản điều khiển cửa sổ duyệt phụ đề; hiển thị lựa chọn bị ẩn, dừng nghe khi đổi bộ lọc và chặn nghe dòng ẩn. 48 kiểm thử đạt, 2 bỏ qua.

## RC753 – Adaptive Voice Production

Đối chiếu số mẫu PCM khai báo với số mẫu khả dụng trước khi nhận cache hoặc chuẩn hóa; phục hồi có chọn lọc WAV bị cắt cụt. 202 kiểm thử mục tiêu đạt.

## RC752 – Semantic Translation

Cảnh báo thay đổi dấu số, tỷ lệ và dấu phân cách giờ khi chữ số vẫn khớp; 79 kiểm thử mục tiêu đạt.

## RC751 – Narrative Understanding

Phân lập trích dẫn trong bộ nhớ bối cảnh và suy luận người nói; 999 kiểm thử liên quan đạt.

## RC750 – Intelligent Character Director

Kiểm chứng giọng cạnh tranh có khoảng nghỉ đầu/cuối, loại mẫu tham chiếu sai miền điểm tin cậy, bảo toàn lệnh hủy trong suy luận embedding. 312 kiểm thử đạt, 1 bỏ qua.

## RC749 – Precision Subtitle Intelligence

Bảo toàn ranh giới nhóm ASR khi phục hồi, kiểm tra chồng lấn hai chiều giữa CTC và câu mới, từ chối quyền sở hữu trùng và timecode/chỉ số sai. 144 kiểm thử mục tiêu đạt.

## RC748 – Deep Acoustic Intelligence
- Short-circuit exact digital silence in acoustic description.
- Skip rescue candidates fully covered by successful VAD evidence; retain partial/failed alternate views and three-call budget.

## RC747 – Unified Recognition Pipeline

Sửa cửa sổ đối chứng lồng nhau và giữ từng câu có cùng timecode khi dùng chung bằng chứng ASR. 131 kiểm thử mục tiêu đạt.

## RC746 – Comprehensive System Recovery

Cô lập hồ sơ kiểm thử, chuẩn hóa import tiến trình con, bổ sung cờ ẩn console cho benchmark TTS, sửa dữ liệu mẫu và cập nhật kiểm thử giao diện cũ. Hồi quy toàn bộ: 6.064 đạt, 12 bỏ qua, 0 thất bại. Chưa nghiệm thu Windows/AI/Portable Offline.

## RC745 – Production Release Candidate

Kiểm chứng từng báo cáo Qt DPI gốc thay vì chỉ tin bản tổng hợp; schema nghiệm thu 7. 193 kiểm thử mục tiêu đạt, 1 bỏ qua. Chưa chứng nhận phát hành Windows/Portable Offline.

## RC744 – Performance & Reliability

Gộp ghi lịch sử ETA với checkpoint đã xác minh, duy trì hai bản sao và bảo toàn lỗi gốc khi ghi checkpoint thất bại. 265 kiểm thử mục tiêu đạt.

## RC743 – Unified Professional Workspace

Đồng bộ khóa Timeline với bảng lời thoại, Inspector và lệnh lưu nội dung/vị trí; tránh focus ô ẩn khi chưa chọn câu. 80 kiểm thử đạt, 3 bỏ qua do thiếu Qt.

## RC742 – Natural Voice Production

Tối ưu tìm khoảng lặng PCM chính xác bằng chuyển trạng thái zero/nonzero, giữ nguyên thứ tự ưu tiên và mẫu đầu ra; 117 kiểm thử mục tiêu đạt.

## RC741 – Contextual Translation Engine

Ưu tiên ngữ cảnh cùng vai/câu nguồn khi giới hạn token, đánh dấu trích đoạn và kiểm chứng ranh giới thuật ngữ nguồn/đích. 59 kiểm thử mục tiêu đạt.

## RC740 – Narrative Intelligence

Cách ly trích dẫn trong dẫn truyện khỏi bằng chứng di chuyển, chuyển cảnh và quan hệ xưng hô; bảo toàn offset. 806 kiểm thử mục tiêu đạt.

## RC739 – Multimodal Speaker Intelligence

Kiểm chứng tính nhất quán của tracklet và trạng thái khuôn mặt trước khi liên kết AV; vô hiệu cache cũ. 289 kiểm thử đạt, 1 bỏ qua.

## RC738 – Intelligent Subtitle Reconstruction

Bảo toàn ranh giới từ và số trong đối chứng OCR/ASR; thống nhất cổng kiểm chứng độ tin cậy và đánh dấu bằng chứng chồng lấn. 308 kiểm thử mục tiêu đạt.

## RC737 – Recognition Engine Optimization

Tái sử dụng PCM nguyên gốc theo cửa sổ chính xác trong đối chứng thích ứng; giảm đọc và chuyển đổi dư thừa, giữ riêng từng nguồn và kênh. 165 kiểm thử mục tiêu đạt.

## RC736 – System Deep Audit

Tách trạng thái cache runtime khỏi chữ ký nghiệm thu; đồng nhất công cụ xác minh với launcher. 26 kiểm thử mục tiêu đạt.

## RC734 – Unified Production Studio

Chi tiết hàng đợi hiển thị cảnh báo nội dung, nguồn checkpoint và số bước chạy/tái dùng; tiếp tục trực tiếp qua hàng đợi hiện có. 224 kiểm thử hồi quy đạt.

## RC733 – Intelligent Performance Director

Chọn trần CPU an toàn theo lịch sử RAM và thời gian khi có chênh lệch rõ rệt; giữ chính sách cũ nếu chưa đủ bằng chứng. 226 kiểm thử hồi quy đạt.

## RC732 – Self-Healing Workflow

Tự phục hồi manifest sản xuất từ bản sao nguyên tử, kiểm chứng lại checkpoint và chỉ chạy công đoạn bị ảnh hưởng. 160 kiểm thử hồi quy đạt.

## RC729 – Deep Speaker Intelligence

Đối chứng embedding: ghi nhớ lỗi theo PCM trong một phiên, phát hiện hồ sơ khác kích thước, kiểm tra hủy sau suy luận và loại mẫu thay thế chồng lấn. 168 kiểm thử hồi quy đạt.

## RC728 – Acoustic Evidence Memory

Cache LRU bằng chứng phổ âm thanh theo SHA-256 nội dung PCM, tối đa 256 kết quả, không giữ PCM. 93 kiểm thử đạt; benchmark lặp và chi phí cache lạnh xem báo cáo.

## RC727 – Adaptive Recognition

Lập lịch nhận dạng lại theo ngân sách mẫu PCM: loại vùng không khả thi trước khi áp dụng hạn ngạch, dành ngân sách cho các câu phù hợp, giảm phần đệm tùy chọn và chỉ ghép vùng khi đủ tài nguyên. Checkpoint retry riêng, giữ nhận dạng chính. 249 kiểm thử hồi quy đạt.

## RC726 – Intelligent Decision Core

Kiểm tra đầu ra toàn chuỗi trước thực thi, xác định nguyên nhân chặn và các nhánh phụ thuộc, dừng sớm khi phát hiện lỗi đích; giữ checkpoint để tiếp tục. 131 kiểm thử hồi quy đạt.

## RC725 – Autonomous Production

Tái tạo báo cáo kiểm chứng bản dịch khi tiếp tục; kiểm tra đầy đủ metadata; phân biệt nghiệm thu tệp và cảnh báo nội dung. 127 kiểm thử đạt.

## RC724 – Unified Smart Workspace

Lọc tác vụ kiểm chứng nguyên ngữ khi đang hiển thị bản dịch; ưu tiên duyệt phiên đang chờ và hiển thị lệnh duyệt/hủy trực tiếp. 117 kiểm thử hồi quy đạt; chưa nghiệm thu Qt Windows.

## RC723 – Natural Dubbing Intelligence

Tự tạo lại câu không vượt kiểm chứng tín hiệu sau chuẩn hóa; tối đa một lần mỗi câu, ba lần mỗi phiên. Không thử lại lỗi backend, không thay đổi chế độ căn chỉnh. 77 kiểm thử đạt.

## RC722 – Semantic Intelligence

Kiểm chứng chữ số Unicode, phân biệt thay đổi thứ tự và số lượng; kiểm tra ranh giới thuật ngữ Latin. Cảnh báo tư vấn, không tự sửa bản dịch. 44 kiểm thử đạt.

## RC721 – Character Intelligence

Kiểm chứng mâu thuẫn người nhận lời thoại; ngăn suy luận người trả lời khi bằng chứng không nhất quán. 412 kiểm thử đạt.

## RC720 – Precision Recognition

Phát hiện bằng chứng lời thoại chưa được phủ ở đầu/cuối câu, kể cả câu một từ; đánh dấu đối chứng thay thế nội dung là chưa xác minh. 68 kiểm thử đạt.

## RC719 – Acoustic Intelligence

Tối ưu hàm phân tích phổ dùng chung, giữ nguyên kết quả; 77 kiểm thử đạt. Xem reports/RC719_ACOUSTIC_INTELLIGENCE.md.

## RC718 – Adaptive Strategy Intelligence

Ưu tiên vùng phục hồi chuyên sâu theo đặc trưng âm thanh khi thiếu ngân sách; tránh xếp hạng vùng không đủ ngân sách. 167 kiểm thử đạt.

## RC717 – Production Acceptance

Kiểm chứng JUnit theo từng nhóm, loại bỏ bằng chứng cũ không hợp lệ; 174 kiểm thử hồi quy đạt. Chưa nghiệm thu toàn hệ thống.

## RC716 – Adaptive Performance Intelligence

Lập chỉ mục ngữ cảnh dịch Gemini một lần mỗi phiên, giữ nguyên lựa chọn mẫu và checkpoint; xem reports/RC716_CONTEXT_PERFORMANCE.md.

## RC715 – Smart Workspace Intelligence

Lọc tác vụ hoàn thiện phụ đề theo điều kiện ASR, hiển thị lý do và tên bước đề xuất; không tự đề xuất xuất hoặc bỏ qua phiên thu thập đang chờ.

## RC714 – Autonomous Dubbing Integrity

Kiểm chứng PCM thực tế sau căn chỉnh và trước xuất; ngăn mất tiếng, sai định dạng, chồng mẫu; bảo toàn tệp cũ khi lỗi. Xem reports/RC714_DUBBING_INTEGRITY.md.

## RC713 – Contextual Translation Intelligence

Prioritize recurring same-speaker source examples; normalize language codes for translation audit. See reports/RC713_CONTEXTUAL_TRANSLATION.md.

## RC712 – Autonomous Speaker Intelligence

Ưu tiên đối chứng giọng cho vùng nghi vấn, xen kẽ vùng đại diện; giữ ngân sách và bảo vệ vai khóa. Xem reports/RC712_SPEAKER_INTELLIGENCE.md.

## RC711 – Autonomous Subtitle Intelligence

Tiếp tục phục hồi theo checkpoint đúng snapshot; giữ các công đoạn đã kiểm chứng, mở lại kiểm chứng khi nội dung/timecode đổi.

## RC710 – Smart Task Intelligence

Lập kế hoạch trước khi chạy, phân loại checkpoint và phụ thuộc, ghi nhận dự kiến và thực tế. Xem reports/RC710_SMART_TASK_INTELLIGENCE.md.

## RC708 – System Validation

Kiểm chứng SHA-256 cho tệp nhỏ, xử lý lỗi đọc phụ thuộc và nghiệm thu mọi nhánh. Xem reports/RC708_SYSTEM_VALIDATION.md.

## RC706 – Intelligent Resource Director

Tự điều chỉnh giới hạn CPU theo lịch sử RAM, sau khi thu hồi model nhàn rỗi và đo lại. Xem reports/RC706_INTELLIGENT_RESOURCES.md.

## RC705 – Self-Verification Intelligence

Kiểm chứng phụ thuộc xuyên chuỗi, phát hiện đầu ra cũ và thử lại có giới hạn khi chuẩn bị phụ đề. Xem reports/RC705_SELF_VERIFICATION.md.

## RC704 – Autonomous Intelligence Core

Kiểm chứng phụ thuộc công đoạn và lý do tái sử dụng checkpoint. Xem reports/RC704_AUTONOMOUS_DIRECTOR.md.

## RC701 – Adaptive Recovery Continuation

Tiếp tục phục hồi vùng chưa thử trong ngân sách; checkpoint dừng giới hạn theo bằng chứng. Xem reports/RC701_ADAPTIVE_COMPLETION.md.

## RC699 – Contextual Completion Workspace

One context-recommended command, grouped alternatives, compact gap navigation. See reports/RC699_COMPLETION_WORKSPACE.md.

## RC691 – Professional Workspace Consolidation

Balanced compact command rows and deferred reflow on visibility/style/layout changes. No ASR/TTS changes. Qt geometry not verified.

RC690 – Adaptive Workspace & Contextual Inspector
Contextual Inspector tabs; compact speech-gap navigation. See reports/RC690_CONTEXTUAL_INSPECTOR.md.

## RC689 – Intelligent Workspace Simplification

Gộp menu batch; cập nhật trạng thái nút phân vai theo dữ liệu. 25 kiểm thử đạt, 1 bỏ qua.

## RC688 – Unified Workspace Design System

Eleven additional responsive command groups; see reports/RC688_WORKSPACE_COMMANDS.md.

## RC687 – Unified Compact Toolbars

- Compact command groups for ASR, speaker review, translation, Gemini API and video export.
- Reflow excludes explicitly hidden commands; preserves distinct callbacks and mixed input layouts.
- Targeted regression: 29 passed, 1 skipped (Qt unavailable).

## RC686 – Compact Command Workspace

Redesigned task, role binding, source maintenance and selected-cue command bars with equal natural-size buttons and responsive rows. Removed the duplicate local stop command; the global dock retains cancellation and receives the active/cancelling state. Preserved distinct callbacks, role selection guards, menu commands, and subtitle processing behavior. Recognition-role buttons use reduced padding. Selected regression: 34 passed, 1 Qt test skipped (PySide6 unavailable). Windows DPI and actual rendered layout remain unverified.

## RC685 – Intelligent Subtitle Resolution Director

Evidence-driven next action; distinguish incomplete and exhausted mixed sessions; avoid default export and repetitive timing recommendations.

## RC683 – Preferred selection

RC683 – Multi-Evidence Recognition Ranking
Based on completed RC682. Added a conservative preferred-selection button to mixed review.
Unwarned candidates are ordered by validated speech-map overlap (additions only), then time and row. The complete selection is validated first; if rejected, bounded greedy fallback validates each trial (128 candidates max). Warned candidates, including conflict groups, remain manual. This is not a calibrated accuracy score or a global optimization. Existing select-all and final transaction validation remain unchanged.
Regression: 50 passed, 1 skipped; GUI not tested. No ASR model inference, no WER/CER benchmark, no independent Balanced/Deep arbitration or word-level ranking. No new dependencies.

## RC682 – Persistent Acoustic Evidence Fusion

Persistent source word evidence and selective cue matching. See reports/RC682_PERSISTENT_WORDS.md.

## RC681 – Word-Level Acoustic Verification

Đối chiếu timestamp từ đã lưu hợp lệ với bản đồ hoạt động lời nói; báo cáo token ngoài vùng hoạt động hoặc phủ dưới 50%, không tự sửa phụ đề và không chạy ASR mới. Chưa kiểm thử Windows/model thực tế.

## RC679 – Cross-Evidence Recognition Intelligence

Cảnh báo hai phía khi đề xuất bổ sung chồng timecode, kể cả giữa các batch; không tự chọn kết quả thắng. Báo cáo Hoàn thiện phụ đề kiểm tra bất thường trên toàn bộ văn bản hiện có, tối đa 40 cảnh báo hiển thị; không sửa dữ liệu. Khi có liên kết bản dịch, không áp đặt ngôn ngữ nguồn lên văn bản hiển thị.

## RC678 – Subtitle Evidence Acceptance Director

Bổ sung cảnh báo nội dung/timecode cho đề xuất phục hồi; không tự xóa lời thoại. Kiểm thử ASR thực tế chưa thực hiện.

## RC677 – Adaptive Recovery Retry Director

Một đợt phục hồi sâu bổ sung có giới hạn cho vùng chưa có đề xuất bao phủ; lưu lịch và checkpoint. Xem reports/RC677_RECOVERY_RETRY.md.

# RC676 – Adaptive Recovery Evidence Ledger

- Per-window geometry ledger reconstructed from persisted schedule and unapproved proposals; states pending batch, no proposal, partial proposal coverage, full proposal coverage. None means no verified speech claim.
- Union of proposal intervals avoids double counting; report lists remaining uncovered durations and up to 40 region timecodes in mixed review. Per-batch partial outcomes persisted; old checkpoint entries retain unknown flags.
- Does not infer successful per-region ASR from batch-level results. No automatic retry or model benchmark yet. Existing RC675 scheduling remains unchanged.
- 30 selected pytest tests passed (including 2 new tests); Python runtime 3.13.5. Windows GUI and real ASR not tested. No new dependencies or models.

# RC675 – Persistent Exhaustive Speech Recovery

- Mixed automatic collection executes all scheduled recovery batches sequentially, within each batch's existing target limits (12 windows, 45 seconds).
- Snapshot-bound queue, cursor, accumulated proposals and partial-batch count persist atomically in mixed-review checkpoint. In-flight batch is not marked complete.
- Exact duplicate proposals are removed; stale callbacks cannot advance a different batch. Manual addition replacement is blocked while a scheduled queue exists.
- Reports attempted batches, not verified speech completeness. Empty output and reported remaining/deferred work are flagged; no automatic declaration of silence.
- Stops automatic continuation on checkpoint write failure when resume enabled. Resume uses identical source, settings, subtitle snapshot and regenerated schedule.
- Legacy/manual addition group without schedule is recollected when automatic mode is explicitly started.
- Existing inference budgets may still defer work inside a batch. No per-region successful inference ledger or automatic retry of deferred regions. No real model or Windows GUI validation.
- 31 targeted tests passed on Linux/Python 3.13; initial TTS tests failed because default data directory was not writable, rerun with isolated VNVOICE_DATA_DIR passed. No new dependencies/models.

# RC674 – TTS Recovery & Recognition Evidence

- Empty/None TTS output: one bounded reload/retry of the same request; no retry for nonempty invalid output or low memory. Existing output preserved on failure.
- Long synthesis reports failed segment and avoids repeating exhausted engine retry.
- Recovery scheduling partitions candidate windows into bounded batches (12 windows / 45 s target per batch). First batch used by mixed collection; remaining batches explicitly reported and report persisted with checkpoint. No automatic execution or per-window completion tracking for remaining batches.
- 24 targeted tests passed on Linux/Python 3.13.5, mock SDK; Windows 11/Python 3.11, live VieNeu inference and real ASR accuracy not verified.
- No new dependencies/models. This is source ZIP, not bundled models/runtime.

## RC673 – Adaptive Noise & Speech Intelligence

- Giảm nhiễu âm sắc hẹp ổn định trên bản đối chiếu riêng, kiểm tra năng lượng và độ nhất quán trước khi sử dụng. Giữ nguyên PCM gốc và số mẫu. Xem reports/RC673_TONAL_INTERFERENCE.md.

## RC672 – Intelligent Audio Quality Director

- Conservative DC correction for quiet AC signal in alternate recovery, preserving sample count and original PCM.
- Invalidate changed recovery epochs; 70 selected tests passed. See reports/RC672_AUDIO_QUALITY.md.

## RC671 – Unified Media Resource Intelligence

- Bounded source SHA-256 memoization with conservative Windows local NTFS ChangeTime checks and full-hash fallback.
- Preserve existing PCM validation and record hash reuse/timing per preparation.
- 67 selected tests passed; see reports/RC671_MEDIA_RESOURCE.md.

## RC670 – Intelligent Media Integrity & Recognition

- Preserve AAC ICC/PS/SBR diagnostics throughout long logs; restrict recovery to known signatures and reject output failures.
- Guard normalization aliases and residual decoder warnings; surface AAC audit categories.
- 53 selected tests passed; see reports/RC670_MEDIA_INTEGRITY.md.

# RC668 – Persistent Unified Completion Pipeline

- Thu thập tự động theo nhóm có giới hạn, lưu và khôi phục đề xuất hỗn hợp theo snapshot, duyệt chung trước khi chỉnh sửa. Xem docs/RC668_PERSISTENT_UNIFIED_COMPLETION_VI.md.

# RC667 – Intelligent Unified Review Director

- Thu thập đề xuất ba loại, duyệt tập trung có lọc, kiểm tra xung đột và áp dụng giao dịch hỗn hợp; rollback nếu lưu snapshot phiên thất bại. Xem docs/RC667_UNIFIED_REVIEW_DIRECTOR_VI.md.

# RC666 – Unified Subtitle Transaction Intelligence

- Dùng chung rollback snapshot cho ba luồng chỉnh sửa; kiểm tra kế hoạch và kết quả ghi timecode. Bộ lập kế hoạch hỗn hợp chưa nối GUI. 97 kiểm thử đạt, 1 bỏ qua. Xem docs/RC666_UNIFIED_SUBTITLE_TRANSACTION_VI.md.

# RC665 – Unified Subtitle Review Workspace

- Dùng chung giao diện duyệt phục hồi và nội dung, nghe nguồn trực tiếp, lịch sử hoàn tác nội dung và rollback khi chèn lỗi. 128 kiểm thử đạt, 2 bỏ qua. Xem docs/RC665_UNIFIED_SUBTITLE_REVIEW_VI.md.

## RC664
- Kiểm tra lại timecode có giới hạn sau phục hồi thay đổi snapshot; checkpoint giữ cờ kiểm tra lại và thời gian từng công đoạn. Callback trùng bị bỏ qua. 103 kiểm thử chọn lọc đạt.

## RC663
- Bổ sung bộ điều phối hoàn thiện phụ đề có duyệt, lưu checkpoint và nút Hoàn thiện tự động.

# RC662 – Unified Subtitle Repair Director

- Lưu và duyệt lại đề xuất timecode theo snapshot, tránh gọi ASR khi cache hợp lệ. Kiểm tra xung đột, khóa, bản đồ âm thanh; bảo vệ khi ghi ô lỗi.
- 103 kiểm thử chọn lọc đạt, 1 bỏ qua. Chi tiết và giới hạn: docs/RC662_UNIFIED_SUBTITLE_REPAIR_VI.md.

# RC661 – Intelligent Subtitle Synchronization

- Đối chiếu vùng nghi thiếu với phần mở rộng của đề xuất timecode khớp chữ, chỉ tính khoảng timestamp từ thực tế; loại đề xuất gần đúng hoặc mở rộng theo VAD.
- Lưu thống kê vùng phủ đủ/một phần cùng snapshot timecode hiện có; dữ liệu không hợp lệ bị từ chối.
- Đề xuất duyệt timecode trước nếu có ít nhất một vùng phủ đủ và bằng chứng bao phủ ít nhất 50% thời lượng nghi thiếu. Không loại bỏ vùng nghi thiếu, không tự sửa nội dung/timecode.
- Kiểm thử chọn lọc: 64 đạt. Chưa nghiệm thu GUI Windows, ASR thực tế, toàn bộ hồi quy. Không thêm model.

# RC660 – Intelligent Boundary Recovery

- Chế độ Chuyên sâu đối chứng PCM gốc cho cả khoảng dư từ 200 ms sau lượt phục hồi một phần. Giữ câu đã phục hồi, chỉ chiếu vào phần chưa phủ; kiểm tra lại trước khi tiêu ngân sách.
- Giữ ngân sách hiện tại, cache ngữ cảnh và quy tắc timestamp từ; bổ sung thống kê phần dư. 145 kiểm thử chọn lọc đạt, 5 kiểm thử mới. Chưa nghiệm thu model/video thật, GUI Windows/DPI hay toàn bộ suite. Không thêm model.
- Chi tiết: docs/RC660_INTELLIGENT_BOUNDARY_RECOVERY_VI.md.

# RC659 – Adaptive Recognition Strategy Director

- Trung tâm hoàn thiện phụ đề: nhóm tác vụ theo mục đích, bố cục hai cột khi đủ chiều rộng theo font metrics, một cột khi hẹp; đưa bước đề xuất lên đầu, chi tiết báo cáo mặc định thu gọn, nút Đóng cố định. Không bỏ tác vụ; giữ kiểm tra snapshot trước khi chạy.
- Gợi ý từ trạng thái có cấu trúc: quét khi thiếu bản đồ; phục hồi khi còn vùng độc lập; xem timecode trước nếu chỉ còn vùng sát biên và chưa có bằng chứng timing. Không tự xác nhận hoặc tự xuất.
- Chuyên sâu: sau lượt ngữ cảnh tăng cường, chỉ thử PCM gốc cho đích chưa có câu hợp lệ, khi hai dạng sóng khác biệt đáng kể và còn ngân sách. Tối đa 4 lượt mới / 30 giây ngữ cảnh trong ngân sách hiện hữu; không thay thế câu đã phục hồi. Cache raw riêng, gồm kết quả rỗng; hủy/lỗi không ghi kết quả. Cache mới tham gia LRU hiện có. Giữ tiến trình dưới 100% đến khi hoàn tất.
- 89 kiểm thử chọn lọc đạt, 9 mới; dữ liệu tổng hợp và ASR giả lập. Chưa nghiệm thu GUI/PySide6, Windows/DPI, toàn bộ suite hoặc model/video thật. Ngưỡng khác biệt dạng sóng là heuristic, không phải nhận dạng tiếng nói. Không thêm model/phụ thuộc. Chưa tự chọn nhiều engine, chưa giải quyết tất cả vùng sát biên hoặc tồn đọng cache đa tiến trình. Không chứng minh tăng tốc/WER/CER thực tế.
- Chi tiết: docs/RC659_ADAPTIVE_RECOGNITION_STRATEGY_VI.md.

# RC658 – Adaptive Multi-Evidence Recovery

- Dùng lại cache ngữ cảnh vùng đơn khi kế hoạch gộp nhóm thay đổi, chỉ khi chiếu bằng chứng hợp lệ vào vùng đích không còn khoảng thiếu từ 100 ms trở lên. Không coi đây là xác nhận đúng nội dung.
- Nếu vùng đơn rỗng hoặc chỉ được bao phủ một phần, giữ cơ hội nhận dạng ngữ cảnh mới. Nếu việc rút gọn nhóm sẽ quay lại cache chưa đủ, giữ ngữ cảnh rộng và chỉ chiếu vào vùng chưa xử lý.
- Thống kê số vùng và thời lượng đích dùng lại trong báo cáo duyệt. Không đổi ngân sách, không thêm model/phụ thuộc. Giữ giao diện RC656 và bước duyệt.
- 194 kiểm thử chọn lọc đạt (5 mới), 4,30 giây; cập nhật test RC551 lỗi từ bản gốc theo logic chọn an toàn hiện tại và kiểm tra hành vi trực tiếp. Không phải benchmark ASR thật. Chưa chạy toàn bộ suite, GUI/DPI Windows, model/video thực tế. Chưa có thuật toán tự chọn model/mode theo vùng hoặc hợp nhất nhiều engine, tự chuyển lượt sau duyệt, đồng bộ đa tiến trình. Không tuyên bố tăng độ chính xác thực tế.
- Chi tiết: docs/RC658_ADAPTIVE_MULTI_EVIDENCE_VI.md.

# RC657 – Intelligent Speech Recovery Director

- Phục hồi theo mode dùng cache ASR thô theo cửa sổ ngữ cảnh thật, tham số, mode, ngôn ngữ, CTranslate2 và checkpoint PCM/model. Không dùng lại cache chiếu vùng RC656 trong nhánh mới; legacy giữ tương thích.
- Dùng lại cả kết quả rỗng, không coi là im lặng; chiếu lại vào đích hiện tại; loại cache hit khỏi bước xếp hạng và ngân sách ASR mới. Không lưu iterator lỗi hoặc dữ liệu malformed. Thêm số liệu cache hit và phương pháp tiền xử lý.
- 159 kiểm thử chọn lọc đạt (5 mới). Chưa nghiệm thu GUI/DPI Windows, model/video thật, toàn bộ suite. Chưa tự lựa chọn mode từng vùng, tự chuyển lượt sau duyệt hoặc giải quyết hết tồn đọng RC656. Không thêm model/phụ thuộc. Chi tiết: docs/RC657_INTELLIGENT_SPEECH_RECOVERY_VI.md.

# RC656 – Adaptive Acoustic Recovery Intelligence

- Thay hộp chọn mode bằng cửa sổ Phục hồi lời thoại có danh sách vùng, timecode, nghe gốc, chọn toàn bộ/bỏ chọn và chọn lượt ưu tiên 12 cửa sổ/45 giây; giữ padding và ngân sách engine RC655. Cân bằng mặc định. Phân nhóm sát biên chỉ là gợi ý, không loại bỏ vùng. Ca nhạc hiển thị ứng viên âm thanh, không khẳng định lời hát.
- Cửa sổ duyệt câu có báo cáo cuộn, nút 2x2, đếm lựa chọn/cảnh báo, nghe kèm nội dung, chỉ cho bổ sung khi có lựa chọn. Gắn cờ câu ngắn sát biên để Chọn câu ít nghi vấn không tự chọn. Kiểm tra lại cấu hình khi nhận kết quả và trước áp dụng.
- Chỉ mục chiếu timestamp từng từ theo bao thời gian bảo thủ; giữ validator cũ. Bỏ xếp hạng âm học ca nhạc nếu không cần phân bổ ngân sách. 201 kiểm thử chọn lọc đạt (6 mới), không phải benchmark ASR. Chưa nghiệm thu GUI/DPI Windows/model thật/toàn bộ test; các tồn đọng RC655 chưa được giải quyết hết. Không cần model/phụ thuộc mới. Chi tiết: docs/RC656_ADAPTIVE_ACOUSTIC_RECOVERY_VI.md.

# RC655 – Shared Acoustic Inference Intelligence

- Hợp nhất checkpoint nhận dạng vùng, đối chứng câu và lấy timestamp từ để phân vai khi PCM, bounds, model, ngôn ngữ, beam/patience, hotwords và engine trùng khớp. Thêm phiên bản CTranslate2 vào khóa; không chia sẻ suy luận dùng tiền xử lý, ngữ cảnh hoặc cấu hình khác. Cache mới có namespace riêng nên không nhập checkpoint vùng RC654.
- LRU mềm 128 MiB / 4096 stage trong mỗi shared_region_asr; chạy sau tác vụ hoàn thành, chỉ xóa stage speech hợp lệ về tên, bảo vệ tệp ngoài cache và liên kết. Không giới hạn toàn bộ cache dự án; file đang khóa có thể vượt ngân sách.
- Thêm bộ đếm process-local speech_chunks hit/miss/bypass và số lượt/thời gian suy luận cụm vào acoustic_report khi có báo cáo. Không phải thống kê toàn pipeline.
- 68 kiểm thử chọn lọc đạt (2 mới). Engine giả lập chứng minh dùng chung giữa ba tác vụ, khác glossary/bounds không tái sử dụng sai. Chưa chạy toàn bộ test, GUI Windows/DPI, model/video thật. Chưa dùng chung suy luận phục hồi khác contract, chưa resume giữa lượt, chưa phân loại nhạc/nhiễu hoặc đồng bộ mọi cache đa tiến trình. Không cần model/phụ thuộc mới. ZIP mã nguồn.

# RC654 – Intelligent Recovery Orchestrator

- Lưu báo cáo timecode theo snapshot RC653, gồm nguồn/model, cấu hình, nội dung, khóa vai, bản đồ lời nói và liên kết nguyên ngữ. Chỉ lưu thống kê, không lưu đề xuất chưa duyệt. Khôi phục khi mở Hoàn thiện phụ đề. Cache lỗi bị bỏ qua; ghi file tạm và thay thế nguyên tử, giới hạn 1 MiB mỗi file.
- Lưu checkpoint sau khi áp dụng thành công lượt phục hồi có duyệt, ràng buộc snapshot phụ đề, nguồn/model/cấu hình, bản đồ lời nói, thời lượng và verifier. Khi mở lại Phục hồi tự động, nếu snapshot khớp, hỏi tiếp tục ngân sách cũ hoặc bắt đầu mới. Không đánh dấu lượt đang chạy hoặc chưa duyệt đã hoàn thành; giữ nguyên giới hạn 2 lượt và 45 giây/lượt. Loại trừ vùng đã thử trong phiên được khôi phục, không kết luận là không có lời. Kiểm tra thay đổi scope trong phiên.
- Không cần model hoặc phụ thuộc mới. 90 test chọn lọc đạt (4 mới); cú pháp kiểm tra. Chưa nghiệm thu Windows/DPI, model/video thật, toàn bộ test. Chưa hợp nhất cache suy luận giữa các tác vụ, chưa resume chính xác lượt đang chạy, chưa phân loại nhạc/nhiễu, chưa thống kê toàn pipeline, chưa đồng bộ đa tiến trình hoặc giới hạn tổng dung lượng cache. ZIP mã nguồn.

# RC653 – Unified Acoustic Acceptance Intelligence

- Trung tâm Hoàn thiện phụ đề kết hợp báo cáo độ bao phủ, đối chứng nội dung RC652 và thống kê căn chỉnh ASR theo từ của tác vụ hiện có. Bằng chứng timecode chỉ trong phiên, ràng buộc nguồn/model/cấu hình, câu, khóa vai, bản đồ âm thanh và liên kết nguyên ngữ; sửa bất kỳ yếu tố nào sẽ không dùng báo cáo cũ. Kết quả đề xuất chưa duyệt không được coi là đã sửa.
- Phân nhóm vùng nghi thiếu bằng chỉ mục biên câu: vùng dài tối đa 700 ms nằm gần biên trong 350 ms được gợi ý kiểm tra timecode; các vùng khác tiếp tục là ứng viên phục hồi/nghe. Không loại trừ bất kỳ vùng nào khỏi tổng hoặc bộ phục hồi. Nhạc dùng vùng PCM ứng viên, không coi là bằng chứng lời hát và không dùng làm mốc VAD căn chỉnh.
- Ghi thời gian tạo đề xuất (không gồm ASR) trong báo cáo phiên. Chuyển phần báo cáo dài vào vùng cuộn của QDialog, giữ nút Đóng cố định.
- Không cần model/phụ thuộc mới. 79 kiểm thử chọn lọc (4 mới); kiểm tra phân nhóm 10.000 vùng giả lập, không phải benchmark video. Chưa kiểm thử Windows/DPI, model thật, toàn bộ test; chưa lưu bằng chứng timecode qua khởi động, chưa resume vòng phục hồi đang dở, chưa phân loại âm học nhạc/nhiễu bằng model, chưa thống kê thời gian toàn pipeline hoặc đồng bộ cache đa tiến trình. ZIP mã nguồn.

# RC652 – Persistent Subtitle Intelligence

- Lưu sổ đối chứng từng câu theo nguồn và cấu hình trong `PROJECT_DIR/subtitle_evidence`, tự khôi phục khi mở Hoàn thiện phụ đề hoặc kiểm chứng ưu tiên. Chỉ lưu dấu vân tay SHA-256 của câu và loại kết quả, không lưu nguyên văn hoặc đề xuất sửa chưa duyệt. Không cần model mới.
- Khóa cache bao gồm metadata nguồn, metadata các file model, phiên bản faster-whisper/ctranslate2 và epoch riêng. Không lưu lâu dài khi không xác định được model. Metadata không phải kiểm tra toàn bộ trọng số bằng SHA-256. Cache lỗi bị bỏ qua; ghi atomically bằng file tạm và os.replace; giới hạn 8 MiB mỗi cache. Không sửa file dự án. Không đồng bộ nhiều tiến trình; lần ghi cuối có thể thay thế cache trước đó.
- Giữ bảo vệ nội dung, timecode, vai và ngữ cảnh RC651. Chỉ khôi phục phân loại, không khôi phục chữ đề xuất chưa duyệt. Kiểm chứng toàn bộ vẫn là thao tác yêu cầu nhận dạng lại; chế độ ưu tiên tránh câu đã có bằng chứng. Checkpoint suy luận cũ vẫn được sử dụng, không cam kết resume chính xác vòng phục hồi tự động.
- 74 kiểm thử chọn lọc đạt (4 test mới), kiểm tra cú pháp. Cập nhật một test GUI giả lập để truyền PROJECT_DIR; không đổi kỳ vọng. Chưa chạy Windows/DPI, model thật, benchmark hoặc toàn bộ test. Chưa tích hợp bằng chứng căn chỉnh từng từ, phân loại nhạc/nhiễu, thống kê hiệu năng chi tiết hay tối ưu thêm hàng trăm vùng thiếu. ZIP mã nguồn không kèm model.

# RC651 – Intelligent Subtitle Acceptance Director
- Sổ bằng chứng trong RAM theo nguồn/cấu hình và dấu vân tay từng câu: nội dung, timecode, vai, karaoke, biên ngữ cảnh âm thanh. Giữ bằng chứng cho câu không đổi khi chèn/xóa/sửa câu khác. Câu có biên ngữ cảnh đổi hoặc trùng dấu vân tay không được tái sử dụng. Không tự xác nhận đề xuất đã áp dụng; câu mới/sửa cần đối chứng lại.
- Kiểm chứng ưu tiên và kiểm chứng toàn bộ/chọn vùng dùng chung sổ bằng chứng; từ chối kết quả khi nguồn, bảng hoặc cấu hình đổi. Không đổi model hay định dạng checkpoint.
- Báo cáo tổng hợp số vùng thiếu, đối chứng trùng chữ, nghi thiếu từ, khác nội dung, thiếu bằng chứng, chưa tới lượt, timecode/cấu trúc và câu bảo vệ. Đề xuất bước tiếp theo. Không coi cảnh báo cấu trúc là kết quả căn chỉnh âm học.
- Dùng chỉ mục khoảng cho việc loại trừ vùng đã thử. Không tăng ngân sách tự động RC649. Không tự phân loại nhạc/tiếng ồn là không có lời; chưa tự nghiệm thu hoặc xuất cuối.
- 97 kiểm thử hồi quy chọn lọc đạt, gồm 5 test mới; kiểm tra cú pháp. Chưa chạy GUI/DPI Windows, model thật, benchmark video, toàn bộ test. Sổ trong RAM chưa lưu qua lần khởi động, chưa theo dõi thay đổi trọng số model cùng tên. ZIP mã nguồn, không kèm model.
# RC650 – Deep Subtitle Verification Intelligence

- Thay QMessageBox nhiều nút bằng QDialog có danh sách tác vụ theo chiều dọc, vùng cuộn, mô tả xuống dòng, chiều rộng nút theo font, kích thước theo vùng màn hình. Hiển thị số câu, vùng nghi thiếu, số đối chứng trùng chữ (bỏ dấu câu/khoảng trắng), chưa xác nhận, chưa tới lượt, cần xử lý timecode, được bảo vệ và lỗi/cảnh báo cấu trúc.
- Kiểm chứng ưu tiên hội thoại: tối đa 32 câu/120 giây âm thanh đích mỗi lượt (ngữ cảnh bổ sung tối đa 350 ms mỗi rìa). Ưu tiên dấu hiệu ít chữ trên vùng lời nói dài, cảnh báo cấu trúc và câu dài. Đây là heuristic, không phải xác suất chính xác. Vùng chồng lấn, ngoài nguồn hoặc không phù hợp giới hạn 0,2–25 giây chuyển sang nhóm cần xem timecode; giữ khóa vai và karaoke. Kiểm chứng toàn bộ cũng loại các câu không phù hợp để tránh làm hỏng cả batch.
- Dùng lại PCM, Whisper và checkpoint engine kiểm chứng vùng hiện có. Phân loại đối chứng chữ trùng, nghi thiếu từ (chuỗi con theo thứ tự), khác nội dung, chưa đủ bằng chứng. Mọi thay đổi phải qua duyệt; không tự sửa timecode từ kết quả chữ. Sổ đối chứng trong RAM chỉ áp dụng cho đúng nguồn, toàn bộ trạng thái phụ đề và cấu hình; khi thay đổi, sổ hết hiệu lực. Câu đã thử không lặp trong chế độ ưu tiên cùng trạng thái; có thể kiểm chứng lại bằng chế độ toàn bộ. Không khẳng định câu trùng ASR là đúng; kết quả không trả về vẫn chưa tới lượt.
- Thêm lối xuất lại phụ đề qua hộp lưu hiện có; không tự xuất hoặc ghi đè và không có chứng nhận nghiệm thu tuyệt đối. Chưa tự động hóa toàn bộ quy trình, chưa kiểm chứng timecode theo từng từ trong báo cáo hợp nhất; dùng tác vụ căn chỉnh hiện có.
- 6 kiểm thử mới, 62 kiểm thử tập trung và 193 hồi quy chọn lọc đạt (có giao nhau). Cập nhật giả lập 7 trường hợp RC595 do RC648 đổi từ hộp xác nhận từng câu sang cửa sổ duyệt hàng loạt; giữ nguyên các tình huống kiểm tra và kỳ vọng. Môi trường Linux/Python 3.13.5 thiếu PySide6; chưa chạy GUI thực, DPI Windows, model thật, benchmark video hoặc toàn bộ bộ test. Không đổi model, phụ thuộc, định dạng checkpoint. ZIP chỉ chứa mã nguồn.

# RC649 – Automatic Subtitle Quality Director (bounded guided recovery)

- Biên tập → Phục hồi lời thoại → Hoàn thiện phụ đề → Phục hồi tự động có duyệt. Chỉ chế độ hội thoại, Whisper; người dùng chủ động bật sau nhận dạng hoặc khi mở lại hướng dẫn. Tự quét một lần nếu thiếu bản đồ hợp lệ. Không chạy tự động mặc định.
- Ưu tiên cửa sổ dài, tối đa 12 cửa sổ và 45 giây đích mỗi lượt, tối đa 2 lượt. Engine cân bằng hiện có giới hạn 18 lượt giải mã mới/90 giây ngữ cảnh mỗi lượt; cả phiên tối đa 36 lượt/180 giây ngữ cảnh ngoài bước quét. Không bảo đảm mọi cửa sổ được giải mã khi hết ngân sách. Không tự thử lại cửa sổ đã gửi trong phiên, vẫn hiển thị phần thiếu. Cần khởi động phiên mới hoặc xử lý thủ công để thử lại.
- Sau khi duyệt và bổ sung mới, kiểm tra độ bao phủ lại, chỉ tiếp tục nếu giảm vùng thiếu; dừng nếu không có kết quả, người dùng hủy, hết ngân sách, hoặc nguồn/cấu hình thay đổi. Không tự ghi chữ hoặc thay thế câu thật; bảo toàn khóa và cơ chế hoàn tác hiện có. Giữ nút chọn/bỏ toàn bộ từ RC648. Dùng callback sau khi worker kết thúc cho phiên tự động.
- Căn chỉnh timecode và kiểm chứng nội dung vẫn là bước riêng có xác nhận. Chưa tự động hóa phát hiện lỗi từ nằm bên trong một câu đã phủ kín, chưa tự nghiệm thu cuối hoặc tự xuất lại; không tuyên bố đạt 100%. Không đổi model, cài đặt phụ thuộc hoặc checkpoint. Phiên chỉ tồn tại trong RAM; checkpoint engine cũ vẫn hoạt động nếu bật.
- 7 kiểm thử mới (bao gồm 2 kiểm thử điều phối giả lập GUI), 32 kiểm thử tập trung và 218 kiểm thử hồi quy chọn lọc đạt (có giao nhau). Một test cũ RC574 kỳ vọng hộp thông báo riêng khi không còn vùng thiếu, không phù hợp luồng RC648; cập nhật kỳ vọng chuyển tới hướng dẫn và không gửi ASR, không bỏ test. Chạy Python 3.13 Linux, chưa kiểm tra PySide6/Windows 11/Python 3.11, model thật, toàn bộ test hoặc benchmark video thật. ZIP mã nguồn không kèm model. Chưa chứng minh cải thiện tốc độ hoặc CER/WER thực tế.

# RC648 – Closed-Loop Subtitle Intelligence

- Thêm Biên tập → Phục hồi lời thoại → Hoàn thiện phụ đề, tự mở hướng dẫn sau ASR và sau khi bổ sung thành công nếu hàng đợi rảnh. Dùng lại bản đồ âm thanh hợp lệ; phân biệt thiếu bằng chứng và không còn vùng nghi thiếu từ 100 ms. Không tự suy luận lặp hoặc chứng nhận chính xác tuyệt đối.
- Duyệt phục hồi có Chọn toàn bộ / Chọn câu ít nghi vấn / Bỏ chọn toàn bộ. Kiểm chứng nguyên ngữ toàn bộ câu đủ điều kiện và duyệt chung một cửa sổ, giữ khóa vai/karaoke/timecode. Duyệt AI văn bản có chọn/bỏ toàn bộ. Tái sử dụng chức năng căn chỉnh và kiểm tra cấu trúc hiện có.
- Không đổi model. Kiểm thử chọn lọc 448 đạt sau khởi tạo cơ sở dữ liệu thử nghiệm; lần đầu 2 lỗi do bảng voices chưa được khởi tạo. 29 kiểm thử tập trung đạt (giao nhau). Chưa chạy PySide6 GUI, Windows 11, model thật hoặc toàn bộ bộ test. Chưa đo CER/WER/timecode hoặc tốc độ thực tế. Quy trình có hướng dẫn và xác nhận của người dùng, không phải chế độ tự động hoàn toàn. ZIP mã nguồn không kèm model.

# RC647 – Speech Recovery Work Consolidation

- CER: bỏ tiền tố và hậu tố khớp hoàn toàn trước khi gọi Levenshtein, giữ mẫu số là độ dài tham chiếu đầy đủ. Dùng chung hàm rút gọn với phân tích chèn/xóa.
- Nếu transcript mới không có cụm lặp liền nhau đủ điều kiện, không phân tích lại hai transcript còn lại. Giữ kết quả cũ kể cả khi vượt giới hạn phân tích.
- Dùng chung thứ tự ưu tiên phục hồi đa dấu hiệu RC630 khi phân bổ lượt TTS bổ sung cho chia vế. Không tăng ngân sách.
- 4 kiểm thử mới; 33 kiểm thử tập trung và 369 kiểm thử hồi quy chọn lọc đạt (có giao nhau). Đối chứng 3.969 cặp chuỗi, trường hợp 1.203 ký tự chỉ đưa vùng 3 ký tự vào Levenshtein. Chưa chạy VieNeu/Whisper thật, Windows 11 hoặc toàn bộ hệ thống. Chưa chứng minh tăng tốc toàn tác vụ hoặc tăng chất lượng giọng. Không đổi model, checkpoint, giao diện hoặc cấu hình cache/INT8. Đây là nâng cấp có phạm vi hẹp, chưa hoàn thành hợp nhất toàn diện kiến trúc TTS. ZIP mã nguồn không kèm model.

# RC646 – Revision and Cache Integrity

Kiểm tra dấu trạng thái nguồn (kích thước, mtime, ctime, inode, thiết bị, đường dẫn) trong tái sử dụng bản đọc và xuất bản chỉ mục. Từ chối nguồn thay đổi sau khi sao chép/xác thực, kiểm tra hủy ngay trước commit, giữ chỉ mục cũ nếu nguồn thay đổi trong lúc hash hoặc trước commit. Không đưa symlink vào chỉ mục mới. Cache audio dùng chung kiểm tra lại nguồn ngay trước commit với dấu trạng thái đầy đủ hơn. Không đổi định danh cache, model hoặc tùy chọn. 4 kiểm thử mới, 25 kiểm thử tập trung, 448 kiểm thử hồi quy chọn lọc đạt (có giao nhau). Chưa kiểm thử model thật, Windows 11 hoặc toàn hệ thống; không bảo đảm khóa với chương trình ngoài, vẫn có khoảng đua trước replace. Chưa chứng minh tăng tốc, chưa hoàn thành hợp nhất toàn diện TTS. ZIP mã nguồn không kèm model.

# RC645 – Checkpoint Copy Integrity

Tái sử dụng đoạn không đổi của bản đọc đã chỉnh sửa dưới khóa không chờ của checkpoint gốc. Sao chép theo khối 1 MiB, kiểm tra hủy, xác thực bản sao một lần thay vì xác thực nguồn và bản sao, kiểm tra metadata nguồn trước commit. Nguồn bận, lỗi I/O hoặc thay đổi được coi là cache miss; tạo lại đoạn theo pipeline hiện có. Không thay đổi key checkpoint, model hoặc chính sách phát âm. Chặn xuất vào thư mục nội bộ bắt đầu bằng dấu chấm trong kho dự án (bao gồm cache chung). 5 kiểm thử mới; 25 kiểm thử tập trung và 397 kiểm thử hồi quy chọn lọc đạt (có giao nhau). Chưa kiểm thử model thật, Windows hoặc toàn hệ thống. Không bảo đảm khóa với chương trình ngoài, không xác thực hash toàn bộ nguồn, có thể tăng số lượt TTS khi checkpoint gốc bận. ZIP mã nguồn không kèm model.

# RC644 – Long TTS Export Conflict Protection

Khóa không chờ theo đường dẫn đích đã resolve và normcase, dùng ProjectLock trong kho dự án `.export-locks`. Tác vụ TTS dài khác cùng kho và cùng đích bị từ chối trước suy luận; khóa được nhả cả khi khóa checkpoint thất bại. Kiểm tra metadata của file đích và đường dẫn resolve trước commit; nếu file xuất hiện hoặc thay đổi trong lúc xử lý, giữ file hiện tại và checkpoint. Không xóa các file khóa để tránh tranh chấp inode. Không đổi model, key checkpoint hoặc cấu hình cache. Kiểm thử mới 5 trường hợp (4 hàm, một tham số hóa); 367 kiểm thử hồi quy chọn lọc đạt. Chưa kiểm thử Windows, model thật, hoặc toàn hệ thống. Phạm vi khóa chỉ TTS dài dùng chung kho; không chặn chương trình ngoài, không loại bỏ race giữa kiểm tra và replace, không bảo đảm phát hiện sửa file nếu metadata bị giữ nguyên. File khóa nhỏ tồn tại theo từng đích. ZIP mã nguồn không kèm model.

# RC643 – Long TTS Export Isolation

Bảo vệ xuất audio dài: từ chối đường dẫn nằm trong thư mục checkpoint 20 ký tự hex của kho dự án, kể cả checkpoint tác vụ khác; từ chối xuất trùng mẫu giọng (đường dẫn resolve hoặc cùng file). Kiểm tra trước tổng hợp. Mỗi lượt xuất sử dụng thư mục tạm riêng trên ổ đích, tự dọn khi thành công, lỗi hoặc hủy thông thường. Chỉ thay thế đích sau xác thực audio, mẫu giọng, hồ sơ model và trạng thái hủy. Không thay đổi checkpoint key, model, thuật toán phát âm hay cấu hình cache. Nếu nhiều tác vụ cùng chọn một đích hợp lệ, lượt commit cuối vẫn có thể ghi đè lượt trước; chưa có khóa đích toàn hệ thống hoặc bảo vệ thay đổi đường dẫn đồng thời. Dừng cưỡng bức tiến trình có thể để lại thư mục tạm. Kiểm thử chọn lọc 375 đạt, 5 kiểm thử mới; cập nhật mock output_path cũ để nhận keyword create_parent. Chưa chạy model thật, GUI Windows hoặc toàn hệ thống; chưa chứng minh tăng tốc. ZIP mã nguồn không kèm model.

# RC642 – Precision Acceptance Diagnostics

Cải tiến công cụ nghiệm thu FP32/INT8: từ chối cặp đo trùng, luồng không hợp lệ, lượt nạp model hoặc RTF không nhất quán; tính tỷ lệ RTF từ dữ liệu từng lượt thay vì tin giá trị tổng hợp. Báo cáo thêm tỷ lệ thời lượng, chênh lệch RMS, khoảng lặng, clipping và cờ RMS bằng 0 cho từng cặp có đủ dữ liệu. Xác thực metadata mẫu giọng sau mỗi tiến trình đo. Không tự động phê duyệt chất lượng hay bật INT8/cache. Kiểm thử chọn lọc 300 đạt, 9 trường hợp mới. Chưa chạy model thật, chưa kiểm tra Windows 11 hoặc toàn bộ hệ thống. Các chỉ số tín hiệu không chứng minh chất lượng phát âm; cần nghe đối chứng và ASR thực tế. Đây là ZIP mã nguồn, không kèm model.

Lệnh trên Windows (thư mục VNVoice, model đã cài):

`BENCHMARK_TTS_PRECISION.bat --output D:\tts_rc642_test --threads 4 --repeats 3 --verify-asr`

Thư mục đầu ra phải chưa tồn tại. INT8 yêu cầu VNNI được xác nhận và VieNeu 3.8.5. Xem comparison.json và nghe WAV cặp FP32/INT8. Không thay đổi cấu hình sản xuất.

# RC641 – Repair Batch Resource Admission

Hợp nhất phạm vi xin tài nguyên cho pha tạo lại TTS trong Lồng tiếng và Tạo giọng dài. Lồng tiếng giữ một scope cho cả lô ứng viên, nhả trước ASR đối chứng. Tạo giọng dài chỉ xin scope khi gặp ứng viên còn hợp lệ. Không thay đổi ngân sách 20 lượt, giọng, tốc độ, thuật toán chấp nhận, hoặc cấu hình cache/INT8. Scope kéo dài qua hậu xử lý của lô, có thể tăng thời gian chờ tác vụ khác; không giữ đồng thời hai model theo thiết kế. Kiểm thử chọn lọc 417 đạt; chưa benchmark model thật/Windows 11.

# RC640 – TTS Comparison Consolidation

Tái sử dụng đối chứng cặp văn bản giống hệt trong cùng lô; rút gọn phần khớp đầu/cuối trước khi đối sánh chèn/xóa. Xem `docs/RC640_Comparison_Consolidation_VI.md`.

# RC639 – Shared Whisper Review Lease

Kiểm chứng TTS dùng chung lease Whisper CPU/int8 hiện có khi sở hữu scope ngoài và đủ RAM; giải phóng khi chuyển engine, hủy hoặc lỗi. Kiểm tra đầu vào trước khi nạp model. Xem `docs/RC639_Review_Lease_VI.md`.

# RC638 – Verification I/O Reuse

Giảm đọc hash audio trùng lặp trong kiểm chứng ASR, giới hạn 512 định danh mỗi lượt, giữ kiểm tra sau suy luận. Xem `docs/RC638_Verification_IO_VI.md`.

# RC637 – Fit Transform Reuse

Tái sử dụng căn chỉnh audio trong cùng tác vụ khi nguồn và tham số giống nhau; giảm đọc header khi phục hồi chia vế. Xem `docs/RC637_Fit_Reuse_VI.md`.

# RC636 – Dubbing Transform Reuse

Tái sử dụng xử lý khoảng đệm và khoảng lặng PCM trong cùng tác vụ. Xem `docs/RC636_Dubbing_Transform_Reuse_VI.md`.

# RC635 – Multi-Voice TTS Diagnostics

Benchmark hỗ trợ `--references` (tối đa 16 mẫu khác nhau), luân phiên từng giọng trên cùng bộ văn bản và báo lượt chạy, encode, cache hit theo mẫu. Đối chứng kiểm tra ranh giới ca văn bản/giọng/luồng CPU và thay đổi metadata của mẫu. Báo cáo lồng tiếng bổ sung `selected_voice_count` và `voice_work` (tên giọng, yêu cầu service thành công, lượt cache audio chung và thời gian service); không tính các lượt tái sử dụng checkpoint trước service vào requests. Không thêm model, thư viện hay tùy chọn GUI. Chính sách cache và engine không đổi.

Đo trên máy đích: `uv run python -m vnvoice.tts_benchmark --warmup --suite --threads 4 --compare-reference --references "D:/voice/a.wav" "D:/voice/b.wav"`. Trong SDK giả lập: 6 lượt với 2 mẫu, adapter thử nghiệm encode 2 lần, hit 4 lần. Không chứng minh giảm encode của SDK thật ở đường dẫn mặc định hay cải thiện RTF/chất lượng giọng. 397 kiểm thử chọn lọc đạt trong 18,13 giây. Chưa chạy model thật, GUI Windows 11 hoặc hồi quy toàn hệ thống. Không tự bật cache hay INT8. Xem reports/rc635_selected_tests.log.

# RC634 – TTS Performance & Quality Audit

Kiểm tra văn bản trước khi xin tài nguyên TTS: đầu vào rỗng/sai kiểu không giải phóng SDK đang nạp, không phát sinh admission. Lỗi native vẫn giải phóng SDK như trước. Đối chứng ASR bỏ tham chiếu model trước khi nhả khóa model (không bảo đảm native giải phóng toàn bộ RAM nếu còn tham chiếu khác). Benchmark tách lượt cold/warm; không có warm thì median_warm_rtf là null. Đối chứng cache tham chiếu chỉ báo chênh lệch warm RTF khi SDK hỗ trợ và tập lượt warm, ca văn bản, số luồng tương ứng khớp; không tự bật thử nghiệm. Không thêm model, phụ thuộc hoặc tùy chọn GUI.

Hồi quy chọn lọc: 415 đạt trong 18,29 giây, gồm 10 ca mới. Trong kiểm thử SDK giả lập, sau đầu vào lỗi vẫn sử dụng model cũ (1 lần nạp thay vì 2 theo hành vi trước). Chưa đo RTF/RAM bằng VieNeu/Whisper thật, chưa nghiệm thu Windows 11 hay toàn bộ test. Không thay đổi chính sách CPU/RAM hoặc ngưỡng chất lượng; cache và INT8 vẫn thử nghiệm. Xem reports/rc634_selected_tests.log.

Đo tại máy đích: `uv run python -m vnvoice.tts_benchmark --profile performance --warmup --suite --thread-sweep`. Đối chứng mẫu giọng: `uv run python -m vnvoice.tts_benchmark --warmup --suite --threads 4 --compare-reference --reference "D:/voice/sample.wav"`. Chỉ chạy khi môi trường và model đã cài; thay đường dẫn bằng mẫu thực tế. RTF thấp hơn là nhanh hơn, không chứng minh chất lượng âm thanh.

# RC633 – TTS Repair Consolidation

Dùng chung chính sách chấp nhận phục hồi cho Lồng tiếng và Tạo giọng dài; kiểm tra dấu vết audio trước khi tạo ứng viên và trước ASR lần hai, không kiểm chứng ứng viên có nguồn đã thay đổi. Giữ kiểm tra tại thời điểm chấp nhận. Lồng tiếng dùng tên ứng viên riêng biệt, dọn raw và ứng viên không được chấp nhận, dọn cả khi hủy hoặc báo cáo lỗi; giữ ứng viên được chọn và audio gốc. Báo cáo Tạo giọng cũ thiếu trường observed vẫn tương thích, giá trị sai kiểu bị từ chối. Giữ giới hạn 20 lượt TTS, RC632 ghép khoảng đệm và ngưỡng chất lượng hiện tại. Không bổ sung model, tùy chọn hay phụ thuộc.

Hồi quy chọn lọc: 379 đạt (18,55 giây), gồm 7 ca mới. Hai ca đối chứng xác nhận bỏ một lượt ASR khi nguồn thay đổi trong lúc tạo ứng viên. Ba lỗi hồi quy tương thích báo cáo cũ trong lần chạy đầu đã được sửa. Chưa nghiệm thu VieNeu/Whisper thật, GUI Windows 11, toàn bộ test hoặc tốc độ dự án thực tế. Kiểm tra metadata không phải khóa file nguyên tử; vẫn có khả năng thay đổi giữa các lần kiểm tra. Cache thử nghiệm và INT8 giữ nguyên. Không thay đổi thuật toán phát âm hay suy luận model. Xem reports/rc633_selected_tests.log.

# RC632 – Repair Join Silence Control

Trong phục hồi hai vế RC631, kiểm tra tối đa 2 giây ở mỗi cạnh trong của WAV PCM16 mono/stereo cùng tần số. Nếu tổng số mẫu zero liên tiếp vượt 600 ms, loại bỏ phần đệm dư, giữ ít nhất 350 ms trong vùng kiểm tra. Không cắt mẫu khác zero, không thay đổi tốc độ hoặc cạnh ngoài; định dạng không tương thích giữ nguyên. Giữ kiểm chứng toàn câu, ngân sách TTS và các điều kiện chấp nhận cũ. Không thêm model hay tùy chọn. Ngưỡng heuristic chưa hiệu chỉnh bằng nghe thực tế; im lặng có nhiễu không được xử lý, khoảng im lặng vượt vùng quét có thể còn dài. Chưa kiểm thử VieNeu/Whisper thật, GUI Windows, toàn bộ test hay chứng minh tăng tốc. Cache thử nghiệm và INT8 giữ nguyên. Hồi quy chọn lọc: 376 đạt (18,09 giây); xem reports/rc632_selected_tests.log.

# RC631 – Adaptive Speech Repair

Lồng tiếng (chế độ duyệt chất lượng) và Tạo giọng dài có phục hồi transcript dùng chung chiến lược tạo lại hai vế đối với đoạn 120–900 ký tự có dấu hiệu thiếu/thừa/lặp lời, khi có dấu ! ? ; hoặc dấu tương đương và khoảng trắng, mỗi vế ít nhất 45 ký tự. Ưu tiên điểm chia cân đối, bảo toàn nguyên văn. Dành một lượt cho mỗi đoạn được chọn, chỉ dùng ngân sách còn dư cho vế thứ hai (tổng tối đa 20 lượt gọi TTS phục hồi, không tính suy luận ban đầu hoặc nội bộ SDK). Kiểm tra tín hiệu từng vế, ghép WAV rồi đối chứng toàn đoạn; giữ nguyên điều kiện CER, kiểm tra nội dung và trạng thái audio. Nếu thất bại, giữ bản hiện tại, không tự thử thêm. Không thêm model hoặc tùy chọn. Ngưỡng heuristic chưa hiệu chỉnh; chưa chạy VieNeu/Whisper thật hoặc GUI Windows, chưa chứng minh cải thiện chất lượng/tốc độ. Có thể tăng lượt TTS so với RC630 khi ít hơn 20 đoạn được chọn; không tăng số lượt ASR theo đoạn phục hồi. Cache thử nghiệm và INT8 giữ nguyên. Hồi quy chọn lọc: 420 đạt, xem reports/rc631_selected_tests.log.

# RC630 – Multi-Evidence Speech Recovery

Bổ sung dấu hiệu thiếu/thừa ròng và cụm lặp ngoài văn bản gốc vào bước đánh dấu kiểm tra, kể cả CER không vượt 15%. Xếp hạng phục hồi dùng CER cộng điểm ưu tiên 0,15 cho lặp hoặc 0,10 cho thiếu/thừa; không cộng dồn hai loại, ưu tiên transcript rỗng. Ngân sách 20 đoạn, giữ cảnh báo đoạn chưa xử lý. Dùng chung Lồng tiếng và Tạo giọng dài. Không thêm lượt ASR cho bước phân tích nhưng có thể tăng số lượt phục hồi đối với đoạn trước đây không được đánh dấu. Ngưỡng heuristic chưa hiệu chỉnh bằng model thật; không chứng minh lỗi audio hoặc tăng tốc. Chưa nghiệm thu Windows GUI, model thật và toàn bộ bộ kiểm thử. Xem reports/rc630_selected_tests.log.

# RC629 – Adjacent Speech Repetition Guard

Bổ sung đối chứng cụm từ lặp liền nhau (1–6 từ) từ transcript ASR trong bước chọn audio phục hồi của Lồng tiếng và Tạo giọng dài. Chỉ đánh dấu suy giảm nếu số lần lặp vượt cả văn bản tham chiếu và bản cũ, tương ứng ít nhất hai từ dư. Chuẩn hóa NFC, không bỏ dấu tiếng Việt; bỏ qua hoa/thường và dấu câu. Giới hạn 4096 từ và 65536 ký tự mỗi văn bản; nếu vượt giới hạn giữ chính sách RC628. Không thêm lượt TTS/ASR. Đây là dấu hiệu từ transcript, không chứng minh lỗi audio. Chưa nghiệm thu model thật, GUI Windows hoặc hồi quy toàn hệ thống. Xem reports/rc629_selected_tests.log.

# RC628 – Aligned Speech Recovery

Bổ sung đối chứng số ký tự xóa, chèn và thay thế theo đường Levenshtein tối ưu, ưu tiên ít thao tác chèn/xóa khi có nhiều đường đồng hạng. Giữ bản gốc nếu số ký tự xóa hoặc chèn tăng ít nhất 3 và 10% chiều dài tham chiếu. Dùng chung Lồng tiếng và Tạo giọng dài. Không thêm lượt ASR/TTS. Giới hạn 250.000 ô cho mỗi phép đối sánh; nếu vượt giới hạn, giữ chính sách RC627. Đây là bằng chứng transcript ASR, không phải xác nhận lỗi audio hay lặp từ. Chưa nghiệm thu model thật, Windows GUI, toàn bộ bộ kiểm thử hoặc tốc độ suy luận. Xem reports/rc628_selected_tests.log.

# RC627 – Recovery Content Balance

Bảo vệ phục hồi TTS khi CER giảm nhưng độ thiếu/thừa ròng của transcript tăng đáng kể. Dùng chung cho Lồng tiếng và Tạo giọng dài. 578 kiểm thử chọn lọc đạt. Xem docs/RC627_RECOVERY_BALANCE_VI.md.

# RC626 – Adaptive Tail Planning

Giảm đoạn đuôi dư thừa trong chế độ adaptive khi có thể kết thúc trong hai đoạn, giữ ranh giới đoạn văn và cụm bảo vệ. 207 kiểm thử chọn lọc đạt. Xem docs/RC626_TAIL_PLANNING_VI.md.

# RC625 – Context-Aware Speech Boundaries

Bảo vệ cụm ngày, giờ và số kèm đơn vị trong phân đoạn semantic/adaptive; giữ giới hạn ký tự, không sửa nội dung. 218 kiểm thử chọn lọc đạt. Xem docs/RC625_CONTEXT_BOUNDARIES_VI.md.

# RC624 – Vietnamese Pronunciation Workflow

Lưu và khôi phục cách đọc tiếng Việt trong phiên video; truyền tùy chọn qua cấu hình sản xuất tự động và hàng đợi. Phân biệt định danh checkpoint theo chính sách phát âm, giữ định danh cũ khi tắt. 202 kiểm thử chọn lọc đạt. Xem docs/RC624_PRONUNCIATION_WORKFLOW_VI.md.

# RC623 – Unified Vietnamese Speech Processing

Dùng chung tùy chọn Cách đọc tiếng Việt cho Tạo giọng, Lồng tiếng và Đọc tài liệu. Giữ mặc định cũ. 273 kiểm thử chọn lọc đạt; xem docs/RC623_SHARED_PRONUNCIATION_VI.md.

# RC622 – Vietnamese Date & Time Pronunciation

RC622 mở rộng tùy chọn Cách đọc tiếng Việt (trước đây là Đọc đơn vị đo tiếng Việt) cho ngày và giờ có từ dẫn rõ ràng. Không thay đổi engine, không tải thêm model. 207 kiểm thử chọn lọc đạt. Xem docs/RC622_VI_DATETIME_VI.md.

# RC621 – TTS Evidence Binding

Gắn báo cáo ASR với trạng thái audio; bỏ qua phục hồi khi bằng chứng cũ, bảo vệ ứng viên lồng tiếng, kiểm tra tín hiệu bắt buộc cho ứng viên phục hồi TTS. Xem docs/RC621_EVIDENCE_BINDING_VI.md.

# RC620 – TTS Recovery Integrity

Bảo vệ audio gốc và ứng viên phục hồi khỏi thay đổi phát hiện được trong lúc kiểm chứng; xác thực thứ tự, CER và văn bản tham chiếu (nếu có) của báo cáo ASR chọn lọc. 304 kiểm thử chọn lọc đạt. Xem docs/RC620_RECOVERY_INTEGRITY_VI.md.

# RC619 – Speech Recovery Evidence

Kiểm chứng chọn lọc không gọi ASR chỉ vì khoảng lặng đầu/cuối; giữ cảnh báo nghe lại. Xác thực văn bản tham chiếu trong báo cáo phục hồi TTS và lồng tiếng nếu trường expected hiện diện. 149 kiểm thử chọn lọc đạt; xem docs/RC619_SPEECH_RECOVERY_VI.md.

# RC618 – Narration Pause Screening

Sàng lọc khoảng gần im lặng kéo dài trong kiểm chứng chất lượng đoạn đọc, không tự cắt hoặc sửa audio. Xem docs/RC618_PAUSE_VI.md.

# RC617 – Inventory & Checkpoint I/O Streamlining

Giảm truy vấn metadata trùng lặp khi xác thực inventory model, bỏ phép băm không dùng khi sao chép checkpoint 1×. Giữ nguyên xác thực danh tính model và mẫu giọng. 281 kiểm thử chọn lọc đạt. Xem docs/RC617_IO_VI.md.

# RC616 – Dialogue Raw Checkpoint Seeding

Tự lưu checkpoint 1× từ WAV nguyên bản tương thích khi lồng tiếng lần đầu ở tốc độ khác 1×, chỉ với hồ sơ model offline xác thực. Không ghi đè checkpoint 1×, không thay đổi DSP. 254 kiểm thử chọn lọc đạt. Xem docs/RC616_UNITY_SEED_VI.md.

# RC615 – Dialogue Speed Reuse

Tận dụng checkpoint lồng tiếng 1.0× khi đổi tốc độ, với hồ sơ model offline xác thực; không thay thế bản giọng tùy chỉnh, không bỏ qua tạo lại cưỡng bức. 77 kiểm thử chọn lọc đạt. Xem docs/RC615_DIALOGUE_SPEED_VI.md.

# RC614 – Intelligent Content Revision

Tái sử dụng đoạn khớp tuyệt đối từ lần xuất gần nhất cùng dự án offline có hồ sơ model xác thực; bảo vệ SHA-256 và tín hiệu. 288 kiểm thử chọn lọc đạt. Xem docs/RC614_CONTENT_REVISION_VI.md.

# RC613 – Intelligent Incremental TTS

Tách tốc độ xuất khỏi định danh checkpoint PCM nguyên bản; giữ checkpoint 1.0 cũ, kiểm tra tốc độ trước suy luận. 281 kiểm thử chọn lọc đạt; xem docs/RC613_INCREMENTAL_TTS_VI.md.

# RC612 – Audio Export Streamlining

Tái sử dụng kết quả probe và PCM chuẩn hóa trong phiên xuất, ghép WAV hỗn hợp mono/stereo tốc độ 1× trực tiếp. Xem docs/RC612_AUDIO_EXPORT_VI.md.

# RC611 – Unified raw audio admission

Thống nhất kiểm tra tín hiệu cache TTS, thay thế mục không đạt, bảo toàn hủy tác vụ. Xem docs/RC611_TTS_PRODUCTION_VI.md.

# RC610 – Unified TTS Quality Director

- Reuse the full transcript review in optional selective narration review, including accepted retry results; validate row count, order and expected text. Keep signal screening and full-review semantics.
- Reject audio changed during ASR; unify dubbing retry result validation and propagate interruption in long TTS. Dubbing already validates decoded PCM, so no extra signal pass is added.
- 228 selected tests passed (9.89 s). No native model benchmark, Windows GUI or full regression. FP32 and experimental cache policy unchanged.

# RC609 – Intelligent Narration Quality

- Conservative opt-in Vietnamese measurement expansion protects recognized compound expressions and handles typographic whitespace. Version narration policy; preserve original files.
- Optional narration screening adds bounded peak/finite scan, flags near silence and invalid signal, and skips unusable signal in selective ASR without claiming verification. Version reviewed audiobook exports. No production engine or experimental cache promotion.
- 238 selected tests passed (10.78 s); no real model benchmark, Windows GUI or full regression. See docs/RC609_NARRATION_QUALITY_VI.md.

# RC608 – Paired TTS Content Verification

- Optional `--verify-asr` on BENCHMARK_TTS_PRECISION.bat reviews both sets of WAVs in one offline Whisper session after both TTS processes exit. Report paired CER, mean CER, worse INT8 pairs and inference calls. Reject mismatched cases, paths, invalid CER and misordered reports. No production precision change.
- 182 selected tests passed (9.20 s). No real VieNeu/Whisper benchmark, Windows GUI or full regression. Cache promotion and automatic engine selection remain deferred.

# RC607 – Native TTS Precision Comparison

- Isolated, explicit FP32/INT8 benchmark using audited VieNeu 3.8.5 precision API, conservative NumPy VNNI gate, sequential subprocesses, warmup and retained paired WAV files. Production engine remains unchanged in precision; no cache or calibration promotion.
- Report wall time, RTF, process peak RSS and basic signal diagnostics; reject timing comparisons with inconsistent SDK thread settings or model reloads. Listening and text verification remain necessary.
- 178 selected tests passed; no native model/Windows GUI/full regression. INT8 model files may need to be downloaded separately. See docs/RC607_TTS_PRECISION_VI.md.

# RC606 – TTS Verification Session Reuse

- Reuse ASR transcripts for byte-identical audio within a single verification invocation, including without persistent checkpoint. CER is recomputed separately for each expected text.
- Bounded LRU: 512 entries, at most 65,536 characters per entry. No persistent cache format change. SHA-256 checked before and after fresh inference; no reuse when file changes. Single uncached chunk avoids extra hashing.
- Check cancellation after resource admission and before inference.
- 100 selected tests passed (2.44 s), including 4 new cases. No real model, Windows GUI or full-system benchmark performed. Unique files can incur extra hashing; no claim of end-to-end acceleration. INT8 and experimental cache promotion deferred.

# RC605 – TTS Reload Safety

Cold-load RAM admission after stale SDK release; avoid nested model admission during synthesis. No precision change.

# RC604 – Persistent TTS CPU Calibration

- Save a measured recommendation explicitly with `BENCHMARK_TTS.bat --profile performance --warmup --repeats 3 --suite --thread-sweep --save-calibration`. On next engine initialization the saved ceiling applies automatically if environment identity matches. No automatic model download or startup benchmark.
- Benchmark bypasses saved and environment TTS caps, not CPU/RAM/task admission limits. Reported threads are the SDK configuration, not measured native thread utilization.
- Valid manual `VNVOICE_TTS_CPU_THREADS` overrides saved calibration; invalid or missing saved data falls back to existing policy. A failed/insufficient sweep does not overwrite previous calibration.
- Host/CPU, SDK/ORT versions, engine source hash and VieNeu environment hash bind calibration; this does not establish exact loaded weight identity. Reset with `BENCHMARK_TTS.bat --clear-calibration` and restart.
- 186 selected tests passed (9.08s), including seven new tests using temporary settings and simulated SDK. No additional dependencies/models. No INT8 integration, real model timing/quality, Windows GUI or full regression. Cache experiments unchanged.

# RC603 – TTS CPU Calibration

- Benchmark three Vietnamese text lengths with `BENCHMARK_TTS.bat --profile performance --warmup --repeats 3 --suite --thread-sweep`.
- Recommend only distinct actual CPU thread counts, stable warm runs; prefer fewer threads within 5% of best median RTF. No automatic settings writes.
- Optional `VNVOICE_TTS_CPU_THREADS=1..8` caps only TTS engine; existing CPU/RAM/task policy remains authoritative. Existing cap may restrict benchmark: remove it before sweeping.
- No new dependencies or models. No INT8 integration, real model benchmark, GUI verification or full regression. Cache experiments unchanged.
- Selected regression: 152 passed in 8.45s. Tests use fake SDK; no real speed or quality claims.

# RC602 – Unified TTS Quality Recovery (ứng viên mã nguồn)
- Dùng chung ngân sách tối đa 20 lượt tạo lại cho mỗi lần kiểm chứng TTS dài và lồng tiếng. Ưu tiên CER cao, giữ thứ tự xử lý ổn định; phần vượt ngân sách giữ cờ review và retry=limit. CER không phải bằng chứng chắc chắn lỗi phát âm.
- Không lấy khóa model cho lượt phục hồi không có câu bị đánh dấu. Kiểm tra tính hợp lệ và thứ tự báo cáo ASR lần hai trước khi thay thế audio trong TTS dài. Tận dụng checkpoint ASR hiện có cho lượt đối chứng lại.
- Đối chứng giả lập 100 đoạn bị đánh dấu: giới hạn 20 lượt tạo lại, 80 đoạn giữ nguyên; lồng tiếng vốn đã có giới hạn 20, nay ưu tiên CER. Không thay đổi engine, model, cấu hình cache thử nghiệm, hoặc kiểm chứng ASR toàn bộ khi người dùng bật.
- 206 kiểm thử chọn lọc đạt (10,88 giây), gồm 5 test mới. Chưa nghiệm thu GUI Windows, model thật, tốc độ hoặc chất lượng nghe, hồi quy toàn hệ thống. Không thêm model/thư viện.

# RC601 – Adaptive Text Planning (ứng viên mã nguồn)
- Nâng cấp phân đoạn thích ứng: không giảm giới hạn chỉ vì mật độ dấu câu cao; giữ giới hạn 75% cho văn bản nhiều CJK. Ưu tiên đoạn văn/câu/cụm gần đầy, dùng khoảng trắng trước khi cắt cứng từ. Không tự sửa nội dung hay phát âm.
- Tạo giọng thông thường trên GUI và hai chức năng xem trước dùng cùng kế hoạch thích ứng. Tác vụ tài liệu/truyện dùng thuật toán mới khi bật adaptive. Lồng tiếng từng câu và API mặc định không thay đổi. Phiên bản policy mới tránh dùng sai checkpoint; có thể phải tạo lại đoạn khi nâng cấp.
- Đối chứng kế hoạch thích ứng 500 ký tự: chuỗi hội thoại ngắn 32→24 đoạn; văn bản lặp 29→22; trường hợp từ dài 2→3 để tránh cắt giữa từ; CJK 7→7. Đây là số đoạn đầu vào, không phải benchmark inference SDK.
- 207 kiểm thử chọn lọc đạt (10,80 giây). Chưa kiểm thử model thật, GUI Windows, toàn bộ hồi quy hoặc chất lượng nghe. Cache thử nghiệm RC598–600 giữ nguyên, chưa bật mặc định. Không thêm model/thư viện.

# RC600 – Adaptive TTS Cache Lifecycle (ứng viên mã nguồn)
- Cache audio dùng chung có thể tự thu hồi các cặp WAV/JSON hợp lệ theo lần sử dụng gần nhất khi đầy; không xóa tệp không nhận diện, checkpoint, đầu ra dự án hoặc cache đời cũ. Giữ giới hạn 1 GiB/2048 WAV, khóa liên tiến trình, sao chép có kiểm tra SHA-256. Nếu tệp không nhận diện chiếm quota, bỏ qua lưu mới. Chỉ áp dụng cho các tuyến cache đã đủ điều kiện.
- Adapter đặc trưng giọng RC598 tự chuyển về API ref_audio chuẩn khi gặp TypeError, ValueError, AttributeError hoặc NotImplementedError trong bước chuẩn bị; vô hiệu tuyến thử nghiệm trong phiên SDK đó. Không bỏ qua lỗi mẫu bị thay đổi hoặc lỗi tài nguyên.
- RUN_TTS_OFFLINE.bat thay thao tác nhập biến môi trường thủ công: khởi chạy offline có opt-in cache audio trong cây tiến trình; không sửa biến hệ thống. Cần tải đủ model trước. RUN.bat và uv run vnvoice giữ mặc định cũ. Không tự bật adapter RC598.
- 172 kiểm thử chọn lọc đạt (9,46 giây), gồm 5 test mới. Chưa có benchmark VieNeu thật, kiểm thử Windows GUI hoặc hồi quy toàn bộ. Chưa hoàn tất nghiệm thu để bật mặc định, phân đoạn thông minh, INT8 hoặc CPU autotune. Không thêm model hay thư viện.

# RC599 – Unified Raw Audio Cache (ứng viên mã nguồn)
- Mở rộng cache audio nguyên bản dùng chung giữa Tạo giọng, Tạo giọng dài/Nghe thử qua pipeline GUI, Lồng tiếng và audiobook offline. Opt-in `VNVOICE_TTS_SHARED_AUDIO=1` và `HF_HUB_OFFLINE=1` cho các tác vụ thường; cần đủ model cục bộ. Audiobook giữ cơ chế chọn cache riêng.
- Cache theo văn bản chính xác, preset, SHA-256 mẫu giọng và hồ sơ model; không phụ thuộc tốc độ hậu xử lý, timecode hoặc định dạng đầu ra. Dùng lại cache trước khi suy luận; giữ checkpoint riêng, không thay đổi nội dung hoặc tốc độ giọng tự nhiên RC598.
- Ràng buộc danh tính model lúc nạp/suy luận đối với pipeline dùng cache. Kiểm tra nguồn và model trước khi lưu. Tách namespace v2 để tránh kế thừa cache cũ chưa ràng buộc model đầy đủ. Cache mới giới hạn 1 GiB/2048 WAV, không tự xóa cache cũ hoặc dữ liệu dự án; khi đầy sẽ bỏ qua lưu mới.
- Tạo lại câu/đoạn cưỡng bức và retry chất lượng không dùng cache chung; pipeline dài có kiểm chứng transcript không tự bật cache. Lồng tiếng báo riêng số lần cache chung và số câu phải tạo mới. Cache SDK đặc trưng giọng RC598 vẫn thử nghiệm riêng.
- 198 kiểm thử chọn lọc đạt (10,80 giây). Chưa nghiệm thu GUI Windows, benchmark VieNeu thật, peak RAM, chất lượng nghe hoặc hồi quy toàn hệ thống. Không thêm model/thư viện. Không bật cache mới mặc định.

# RC598 – TTS Core Performance & Natural Dubbing (ứng viên mã nguồn)
- Kiểm tra đúng VieNeu SDK v3.8.5: Turbo ONNX mặc định FP32, SDK có cache đặc trưng giọng theo nội dung file và infer_batch chạy tuần tự trên CPU. Không bật batch, INT8 hoặc Nano mặc định.
- Thử nghiệm opt-in `VNVOICE_TTS_REF_REUSE=1`: dùng API encode_reference và voice dictionary để tránh đọc/băm lại cùng mẫu trong cùng phiên model; giới hạn 16 mẫu, tối đa 512 KiB mỗi mẫu, kiểm tra metadata nguồn, giải phóng cache khi SDK bị hủy. Chỉ áp dụng đúng lớp/version/backend đã đối chiếu; mặc định giữ phương thức SDK cũ. Không lưu đặc trưng giọng xuống đĩa.
- Benchmark TTS bổ sung đối chứng hai tuyến xử lý mẫu, giới hạn CPU 1–8 luồng, quét 2/4/6/8, số lượt cache, thời gian từng giai đoạn và RTF. Không tự chọn cấu hình mới, chưa kiểm chứng chất lượng model thật.
- Giao diện Lồng tiếng mặc định chọn Giọng tự nhiên · không chồng giọng; giữ các lựa chọn cũ. Không ép tốc độ riêng từng câu; có thể dời câu sau, lệch hình, từ chối xuất nếu vượt cuối video. Đối chứng giả lập cho thấy tránh tạo lại cụm lời thoại khi đủ tổng thời lượng.
- 233 kiểm thử chọn lọc đạt (12,31 giây). Chưa nghiệm thu GUI Windows, RAM peak, benchmark model thật, chất lượng âm thanh hoặc hồi quy toàn bộ. Không thêm model/thư viện.

# RC597 – Locked Speaker Anchor Reuse (ứng viên mã nguồn)
- Sau tách câu, chỉ giữ nhãn nhân vật khi mọi cụm người nói trong câu ánh xạ một-một với vai đã khóa. Mỗi ánh xạ cần ít nhất hai mốc không chồng lấn, mỗi mốc ≥600 ms, điểm hỗ trợ ≥0,90, không có vai cạnh tranh. Điểm hỗ trợ không phải xác suất. Không dùng tên cụm Sherpa làm tên nhân vật. Nếu thiếu bằng chứng, tất cả phần của câu vẫn để trống vai.
- Bảo vệ thẻ karaoke ASS, kiểm tra khóa sau thay đổi chỉ số dòng, vô hiệu cache bảng, xác minh dữ liệu và khôi phục snapshot khi cập nhật lỗi; lưu phiên sau khi tách. Báo số câu giữ vai và cần phân vai. Vẫn phải duyệt đề xuất; chưa tích hợp tự động tách vào pipeline Phân vai.
- 361 kiểm thử chọn lọc đạt, 2 bỏ qua (16,14 giây). Chưa có nghiệm thu GUI Windows, suy luận model thật, benchmark độ chính xác hoặc hồi quy toàn bộ. Không thêm model/thư viện.

# RC596 – Shared Speaker Segmentation (ứng viên mã nguồn)
- Tách lời thoại theo người nói dùng timestamp hợp lệ trong phiên trước khi gọi ASR vùng. Chỉ loại khỏi hàng đợi các câu có đề xuất vượt qua toàn bộ kiểm tra hiện hành; cache thiếu hoặc sai cấu hình vẫn nhận dạng vùng. Không thay đổi giới hạn ASR bổ sung 32 vùng / 120 giây.
- Truyền thư mục checkpoint PCM và tùy chọn sửa cụm Sherpa từ giao diện phân vai vào tác vụ tách; tận dụng cache Sherpa hiện có nếu khóa khớp. Không tái sử dụng trực tiếp nhãn vai, vẫn cần phân vai sau tách. Không tự áp dụng đề xuất.
- 260 kiểm thử chọn lọc đạt, 2 bỏ qua. Chưa kiểm thử GUI Windows, model thật hoặc hồi quy toàn hệ thống. Chưa hợp nhất hai tác vụ thành một, chưa CTC, không thêm model/thư viện.

# RC595 – Role-aware Content Verification (ứng viên mã nguồn)
- Cho phép kiểm chứng câu nguyên ngữ đã gán vai nhưng chưa khóa; bảo vệ karaoke kể cả thẻ ASS, giữ timecode, ID câu và trường vai. Không thay đổi thuật toán suy luận RC593.
- Kiểm tra kết quả trùng/ngoài phạm vi, nguồn và trạng thái bảng, khóa trước/sau duyệt; từ chối tạo khóa sai hoặc câu trùng mới. Cập nhật nội dung theo lô, vô hiệu cache, xác minh và khôi phục khi lỗi. Giữ cơ chế cảnh báo track lồng tiếng cũ theo fingerprint.
- 334 test chọn lọc đạt, 2 bỏ qua. Chưa nghiệm thu GUI Windows, model thật, benchmark hay hồi quy toàn bộ. Chưa hợp nhất tách câu và phân vai, CTC hoặc kiểm chứng AI văn bản. Không thêm model/thư viện.

# RC594 – Intelligent Subtitle Repair (ứng viên mã nguồn)
- Kiểm tra & báo cáo bổ sung sửa cấu trúc theo lô: chồng lấn ≤150 ms và vượt cuối video ≤250 ms, giữ ít nhất 500 ms. Không đổi nội dung, thứ tự, thời điểm bắt đầu, trường phân vai; bảo vệ câu khóa/karaoke.
- Duyệt mức chồng lấn và số cảnh báo trước/sau; kiểm tra lại nguồn, bảng, khóa, thời lượng và liên kết nguyên ngữ. Cập nhật theo lô, vô hiệu cache, xác minh kết quả và khôi phục ô nếu ghi lỗi. Hoàn tác trong giới hạn lịch sử hiện có.
- 277 kiểm thử chọn lọc đạt, 2 bỏ qua. Chưa nghiệm thu GUI thật, Windows/DPI, model hoặc hồi quy toàn hệ thống. Không thêm model. Chưa hợp nhất kiểm chứng âm học, CTC hay phân vai.

# RC593 – Intelligent Content Verification (ứng viên mã nguồn)
- Kiểm chứng câu đã chọn dùng ngữ cảnh tối đa 350 ms mỗi đầu trong khoảng trống, chia sẻ khoảng trống giữa câu liền kề, kể cả câu không chọn. Không tăng số lượt suy luận. Chỉ lấy nội dung nằm trong timecode gốc; từ cắt biên, token thiếu, kết quả yếu hoặc chồng lấn bị từ chối. API cũ giữ hành vi khi không truyền context_bounds.
- Báo cáo số câu trùng nội dung và chưa đủ bằng chứng. Giữ nguyên timecode, giới hạn bảo vệ vai và karaoke. Không thêm model.
- 267 test chọn lọc đạt, 3 bỏ qua trước cập nhật metadata; chưa nghiệm thu GUI/Windows, model thật hoặc hồi quy toàn bộ. Chưa tích hợp CTC, sửa timecode khi kiểm chứng hoặc hợp nhất phân vai.

# RC592 – Acoustic Boundary Intelligence (ứng viên mã nguồn)
- Dùng bản đồ lời nói đã xác thực theo nguồn và thời lượng, không thêm lượt VAD. Chỉ mở rộng biên của đề xuất timestamp hiện có khi cả hai biên nằm trong 250 ms của một vùng lời nói, mỗi đầu mở rộng tối thiểu 60 ms; không rút ngắn từ. Không lấn câu liền kề hoặc timestamp khác. Mọi đề xuất mở rộng cần nghe lại. Không áp dụng cho bản đồ nhạc.
- 132 test chọn lọc đạt, 2 bỏ qua; chưa nghiệm thu Windows/GUI hoặc âm thanh thật. Không thêm model. Chưa tích hợp CTC, chưa đưa tính toán ra khỏi GUI, chưa cải tổ các công cụ Biên tập khác.

# RC591 – Shared Acoustic Evidence (ứng viên mã nguồn)
- Tái sử dụng timestamp Whisper chính trong phiên khi cache hợp lệ; không giải mã/nạp model trên cache hit. 121 test đạt, 2 bỏ qua. Xem docs/RC591_SHARED_ACOUSTIC_EVIDENCE_VI.md.

# RC590 – Guided Speech Alignment (ứng viên mã nguồn)
- Dùng mốc lệch và độ trôi để định hướng tìm kiếm word timestamp; xác minh toàn nhóm và đánh dấu cần nghe lại.
- 123 test chọn lọc đạt, 2 bỏ qua. Xem docs/RC590_ACOUSTIC_ALIGNMENT_VI.md.

# RC589 – Adaptive Speech Alignment (ứng viên mã nguồn)

- Bổ sung căn chỉnh theo nhóm câu, khớp gần đúng có giới hạn và yêu cầu duyệt, thống kê nguyên nhân không có đề xuất; tích hợp sửa chồng lấn từ báo cáo. Giữ nguyên bảo vệ phụ đề, bản dịch, model và dependency.

- 241 kiểm thử chọn lọc đạt, 2 bỏ qua; 1188 tệp Python qua AST. Chưa nghiệm thu GUI/Windows, model thật hoặc hồi quy toàn bộ. Xem docs/RC589_EDITING_OVERHAUL_VI.md.

# RC588 – Preview Startup Recovery

Fixes the reported Windows startup AttributeError in VideoOverlayView. Guard virtual Qt callbacks during initialization, retain viewport reference for event filtering, initialize timers before enabling input handling. RC587 recognition behavior unchanged.

Validation: 74 passed, 1 skipped (PySide6 unavailable). No real Windows startup or full regression verified. Existing RC583 mock fixture now initializes the readiness flag and saved viewport. No new dependencies.

# RC587 – Adaptive Recognition Quality Director (ứng viên mã nguồn)
- Ưu tiên kiểm chứng nội câu ngắn trước trong chế độ thường, sau vùng trống và câu yếu; giữ nguyên ưu tiên high_recall. Thống nhất khóa sắp xếp giữa bước lập hàng đợi và bước phân tích âm học.
- Đối chứng giả lập: ngân sách 4 giây, câu dài 3 giây và câu ngắn 1 giây; RC587 dùng 2 giây cho hai lượt đồng thuận của câu ngắn, giữ câu dài trong báo cáo hoãn. Không tự thay đổi phụ đề gốc. Thay đổi đánh đổi ưu tiên câu dài có thể có giá trị cao hơn; chưa có benchmark model thật.
- 32 kiểm thử chọn lọc đạt; 401 đạt, 1 bỏ qua, 4771 không chọn trong hồi quy mở rộng (20,52 giây). Hai nhóm có giao nhau. Chưa chạy hồi quy toàn bộ, GUI/DPI, RAM hoặc suy luận AI thật Windows. Không thêm model/thư viện.
- 1186 tệp Python qua AST.

# RC586 – Unified Internal Gap Recognition (ứng viên mã nguồn)

- Pipeline nhận dạng chọn lọc chính truyền internal_audit=True vào recover_selectively, bổ sung kiểm chứng nội câu có bằng chứng VAD trong chế độ thường. API độc lập mặc định không đổi; chế độ high_recall giữ chính sách cũ.
- Chỉ thêm câu không bị suspicious, có word timestamp hợp lệ, dài 0,3–12 giây; ưu tiên sau vùng trống và câu yếu. Không tự sửa lời thoại, cần hai lượt đồng thuận mới báo đề xuất.
- Giữ ngân sách cũ; có thể thêm lượt suy luận trong phạm vi ngân sách, không tuyên bố tăng tốc.
- 416 test đạt, 1 bỏ qua, 4754 không được chọn; 15,51 giây. Tám trường hợp mới và kiểm tra định tuyến tích hợp. 1185 tệp Python qua AST. Lượt đầu phát hiện test chính sách API cũ và giới hạn ngân sách; đã giữ mặc định API, chỉnh fixture và chạy lại nhóm chọn lọc. Chưa chạy hồi quy toàn hệ thống, GUI/DPI, RAM, model thật Windows. Không thêm model/thư viện.

## RC585 – Recovery Evidence Integrity (candidate)

- Pipeline chọn lọc báo cáo chính xác các phần khoảng trống không có VAD, kể cả khi phần khác đã được lên lịch; vùng VAD dưới 200 ms được báo cáo riêng, không tự suy luận thêm.
- API audit_coverage ở chế độ selective/contextual giữ câu tin cậy cao nếu khoảng trống nội câu có bằng chứng VAD; không tự sửa nội dung. Pipeline chính chọn lọc vẫn dùng recover_selectively; không tuyên bố thay đổi định tuyến chính.
- Kiểm tra hủy sau khi cấp quyền Whisper recovery, trước transcribe.
- 251 test mở rộng đạt trước chỉnh sửa nhãn báo cáo cuối; 13 test chạy lại đạt sau chỉnh sửa cuối. Hai nhóm giao nhau. 1184 tệp Python đạt kiểm tra cú pháp. Hồi quy toàn bộ bị ngắt khoảng 12%, chưa thấy lỗi trong phần chạy. Chưa nghiệm thu GUI/DPI, RAM, model thực tế Windows; không có benchmark toàn tác vụ. Không thêm model/thư viện.

## RC584 – Preview Geometry & Recovery Reliability (candidate)

RC584 – Preview Geometry & Recovery Reliability (ứng viên mã nguồn)
- Bỏ cập nhật scene khi tỷ lệ video không đổi; từ chối kích thước không hữu hạn hoặc không dương.
- Preview nhúng vẫn giới hạn chiều cao nếu cửa sổ chính fullscreen; chỉ fullscreen của video bỏ giới hạn.
- Fit sau khi cập nhật giới hạn chiều cao; giải phóng dialog fullscreen sau khi trả widget về layout.
- Kiểm tra hủy đối chứng ngay sau khi vào lease suy luận, trước khi đọc PCM/nạp model.
- 163 kiểm thử chọn lọc đạt (bao gồm 12 trường hợp mới); 1183 tệp Python phân tích cú pháp thành công.
- Không có PySide6, chưa nghiệm thu GUI/DPI Windows, model thật, hồi quy toàn bộ. Không đổi thuật toán nhận dạng chính, không có benchmark toàn tác vụ.

## RC583 – Preview Interaction Reliability (candidate)

RC583: sửa tương tác Preview. Không ghi đè thanh tua khi kéo; khôi phục trạng thái blockSignals; actionTriggered hỗ trợ thao tác người dùng (không gọi seek khi cập nhật giá trị bằng mã); dùng thời gian nhấp đúp hệ thống và bỏ lần nhả chuột sau nhấp đúp. Giữ nguyên thuật toán nhận dạng RC582. 150 kiểm thử chọn lọc đạt; chưa kiểm thử Qt thực tế, Windows DPI, model hoặc hồi quy toàn bộ.

## RC582 – Transparent Preview & Recognition Scheduling (candidate)

Thanh Preview hai hàng, overlay bán trong suốt khi toàn màn hình; hai hàng đợi thích ứng giữ nguyên thứ tự đối chứng. Xem docs/RC582_AUDIT_VI.md.

## RC581 – Adaptive Recognition Pipeline (candidate)

Chỉ mục thời gian phụ đề cho đối chứng độc lập; cập nhật gia tăng sau khi chấp nhận câu. Xem docs/RC581_AUDIT_VI.md.

## RC580 – Unified Recognition Budget

- Hoàn trả reservation khi suy luận độc lập bị từ chối; xét vùng thay thế còn đủ ngân sách.
- Không tăng giới hạn, không xóa vùng chưa xác minh.

## RC579 – Deep Recognition Intelligence (candidate)

Chuyển vùng nghi thiếu bị từ chối ngân sách Whisper sang hàng đợi đối chứng độc lập có giới hạn; không tự chèn phụ đề chưa xác minh. Xem docs/RC579_AUDIT_VI.md.

## RC578 – Intelligent Workflow Consolidation (candidate)

Dùng chung vòng đời embedding Sherpa giữa đối chiếu và sửa cụm thử nghiệm; không thay đổi thuật toán. Xem docs/RC578_AUDIT_VI.md.

## RC577 – Unified Workspace Optimization (candidate)

Xuất video chỉ sử dụng track thuyết minh khi chế độ âm thanh yêu cầu; tính fingerprint một lần. Xem docs/RC577_AUDIT_VI.md.

## RC576 – Smart Contextual Inspector (candidate)

Đồng bộ nội dung và vị trí phụ đề theo thay đổi thực tế; chặn tín hiệu khi nạp giá trị từ bảng, giữ một lượt làm mới Preview cuối; đổi nhãn tab Kiểu chữ. Xem docs/RC576_AUDIT_VI.md.

## RC575 – Intelligent Contextual Toolbar (candidate)

Gom tùy chọn Preview, phân nhóm Hiển thị, bỏ lệnh quét trùng trong menu ngữ cảnh và tránh repaint khi zoom/lớp không đổi. Xem docs/RC575_AUDIT_VI.md.

## RC574 – Unified Editing & Recovery Director (candidate)

Tinh giản menu Biên tập, bỏ lệnh trùng, tự quét vùng nghi thiếu khi chưa có bằng chứng hợp lệ. Xem docs/RC574_AUDIT_VI.md.

## RC573 – Intelligent Recognition & Recovery (candidate)

Tái sử dụng lượt ASR rỗng khi đầu vào chính xác trùng khớp; giữ vùng chưa xác nhận cho phục hồi sâu. Kiểm tra checkpoint trước khi đọc PCM trong phục hồi sâu. Xem docs/RC573_AUDIT_VI.md.

## RC572 – Exact Region Pipeline Consolidation (candidate)

Dùng chung checkpoint nhận dạng vùng chính xác giữa API vùng đơn và kiểm chứng câu; mở PCM một lần cho cả nhóm suy luận, giữ kết quả theo từng vùng. 90 kiểm thử chọn lọc đạt; hồi quy toàn bộ chưa hoàn tất. Xem docs/RC572_AUDIT_VI.md.

## RC571 – Resource Boundary Consolidation (candidate)

Chỉ thu hồi model đang lưu; bỏ thăm dò RAM khi buộc giải phóng; bắt đầu đo cache sau khi nhận quyền thực thi. Xem docs/RC571_AUDIT_VI.md.

## RC570 – Integrated Production Validation (candidate)

Mở rộng dấu vân tay nghiệm thu cho tài nguyên GUI, dấu phiên bản, launcher và dữ liệu mẫu; từ chối JUnit có kết quả mâu thuẫn; sửa môi trường import của kiểm thử PCM đa tiến trình. 87 + 46 kiểm thử chọn lọc đạt; hồi quy toàn bộ chưa hoàn tất. Xem docs/RC570_AUDIT_VI.md.

## RC569 – Unified Intelligent Workspace (candidate)

Mixer Pro theo ngữ cảnh; không chuyển layout khi trạng thái không đổi; hoãn quét Whisper/Sherpa khi khu model đóng; thu gọn API cục bộ; cấu hình pytest nhận thư mục gốc và src. Xem docs/RC569_AUDIT_VI.md.

## RC568 – Experimental Feature Consolidation (candidate)

Tùy chọn Q8 v2 và sửa cụm người nói chỉ có hiệu lực trong phiên GUI; ẩn và đặt lại khi không phù hợp, preset dùng Q8 v1. Kiểm tra hàng đợi trước khi xác thực model. Xem docs/RC568_AUDIT_VI.md.

## RC567 – Intelligent Media Export Optimization (candidate)

Tái sử dụng metadata ffprobe trong nhánh phối âm; chỉ đưa timestamp tiến trình FFmpeg vào hàng đợi. Không thay đổi encode, không thêm model. Xem docs/RC567_AUDIT_VI.md.

## RC566 – Intelligent Dubbing Optimization

Tối ưu kiểm tra PCM16 và bỏ lượt đọc header dư thừa khi câu vừa khung. Xem `docs/RC566_AUDIT_VI.md` và `reports/RC566_TESTS.txt`. Chưa nghiệm thu toàn bộ.

## RC565 – Intelligent OCR Optimization (candidate)

- Bỏ qua ảnh xám uint8 đồng màu hoàn toàn khi dùng Tesseract Cân bằng không viền/đối chứng; giữ mọi mốc lấy mẫu.
- Tái sử dụng khóa SHA-256 ảnh đã tính, tránh sao chép khung ảnh trong nhánh batch; chỉ đếm khóa thực sự được OCR.
- Không thêm model hoặc phụ thuộc. Xem docs/RC565_AUDIT_VI.md.

## RC564 – Unified Processing Optimization (candidate)

- Tái sử dụng mẫu PCM đã đọc cho nhận dạng tại điểm và vùng riêng; chia sẻ cache PCM với đối chứng giọng/tổng hợp khi resume bật.
- Không thêm model hoặc phụ thuộc; xem docs/RC564_AUDIT_VI.md.

## RC563 – Dirty-region Timeline & Preview Consolidation (candidate)

- Giới hạn truy vấn và vẽ waveform/phụ đề theo vùng repaint, tránh cập nhật lựa chọn không đổi; đồng nhất chữ ký nguồn preview với cache, xử lý thay đổi thời lượng.
- Không thêm model hoặc phụ thuộc. Xem docs/RC563_AUDIT_VI.md.

## RC562 – Runtime & Casting Consolidation (candidate)

- Sửa giải phóng SDK VieNeu cũ; giảm cập nhật và lưu hồ sơ phân vai theo lô; tái sử dụng widget khi kho vai và giọng không đổi.
- Đồng bộ sáu kiểm thử lịch sử với thiết kế hiện hành, giữ test hồi quy. Xem docs/RC562_AUDIT_VI.md.

## RC561 – Workspace consolidation (candidate)

- Tinh giản tùy chọn ASR, phân vai, dịch; kiểm soát kiểm chứng thử nghiệm và cải thiện tổng hợp benchmark.
- Xem docs/RC561_AUDIT_VI.md để biết phạm vi, kiểm thử và tồn đọng.

## RC560 – Recognition Intelligence Benchmark
- Mở rộng benchmark A/B hiện có: WER có điều kiện, cue thiếu/dư theo độ phủ, tổng hợp trung vị từng clip, gate chất lượng mở rộng. Không đổi ASR RC559.
- Dùng cùng harness RC560 để chạy RC550/RC560; xem docs/RC560_RECOGNITION_AB_VI.md.

# RC559 – Local Confidence Recovery

- Preserve independently confirmed reliable rows when another confirmation row is weak, provided the complete confirmation timing geometry is valid. Keep weak rows as conflict evidence; never use them as positive confirmation.
- Three targeted tests; no new dependencies or models.

# RC558 – Measured Recovery Admission

- Use conservative task-local inference timing estimates to avoid likely budget overruns in adaptive gap recovery; preserve cache hits and unresolved evidence.
- Four new tests; expanded regression: 1263 passed, 2 skipped.

# RC557 – Segment-Level Recovery Agreement

- Verify internal timing across ASR views; salvage uniquely matched non-conflicting rows when whole-window agreement fails. Retain explicitly disputed short residuals for review.
- 29 focused tests; 1259 passed, 2 skipped in expanded regression.

# RC556 – Adaptive Partial Coverage Recovery

- Recheck substantial residual VAD after confirmed gap recovery; bounded follow-up and adaptive context padding.
- 1248 passed, 2 skipped in expanded regression.

## RC555 – Exact Recognition Evidence Reuse

- Enable point recognition checkpoints for primary and nonempty retry results; preserve absolute offsets and review flags.
- Bind selective recovery stage checkpoints to exact processed PCM digest and include them in cache eviction.
- Report cached point ASR calls separately.

## RC553 – Demand-adaptive main recognition recovery

- Adapt high-recall selective recovery to actual gap demand within the existing shared budget; use contiguous context on empty retries, retain unconfirmed candidates for optional independent verification, report final coverage.
- Five new regression tests; real ASR and Windows acceptance pending.

# RC552 – Context-first Missing Dialogue Recovery

- One primary packed pass plus selective real-context recovery in balanced dialogue mode.
- Share PCM fingerprints across verification engines and report worker timing.
- Require individual review of residual proposals.

# RC551 – Precision Point Recognition

- Dedicated bounded dialogue point ASR with guarded FFmpeg seek and full PCM fallback.
- One optional uncovered VAD-island retry, marked for manual listening.
- Preserve existing music/batch workflow and review protections.

## RC550 – Selective AV reuse and audio fallback

- Reuse complete SFace comparisons in the existing bounded RAM cache.
- Permit acoustic-only unified review when no visual window qualifies.
- Keep manual anchor confirmation and all resolution safeguards.

## RC549 – Resilient Character Reference Profiles

- Recover exact unique surviving reference samples as an explicitly accepted draft after subtitle edits.
- Show sample counts, current label differences and bank readiness; retain manual confirmation and quality gates.
- Keep TTS bindings and speaker labels unchanged.

## RC548 – Session AV Resolution History

- Preserve one guarded undo after closing the unified review dialog; expose it in the existing review menu.
- Revalidate source, exact table state, locks and voice bindings before undo.
- Complete RC4xx and RC5xx regression groups separately.

## RC547 – Guided AV Resolution

- Explicit row-level suggestions corroborated by voice and face against an existing named reference; reject conflicts, locked rows, duplicate PCM and existing source TTS bindings.
- Checkbox approval and guarded undo within the unified report; no whole-label merge or automatic application.

## RC546 – Priority ASD Scheduling

- Alternate flagged and representative bursts before spending ASD budget; preserve chronological reports and existing caps.
- Include priority plan in session cache key; report actual scored flagged windows and ASD calls.
- Preserve manual review and existing casting algorithm.

## RC545 – Risk-Adaptive Speaker Review

- Three opt-in unified AV review budgets; prioritize diagnostic flags while retaining label-balanced coverage.
- Budget-aware session cache invalidation and diagnostic coverage summary.
- Preserve primary casting algorithm, manual approval and RC544 compact workspace.

## RC544 – Compact Speaker Workspace

- Consolidate five review buttons into unified review plus method menu; keep distinct acoustic, visual and context routes.
- Remove redundant one-choice backend selector and nested full-width casting panels. Compact role actions, grouped management menu, selection-aware preview/navigation and restore selected visible role after refresh.
- Preserve experimental opt-in, queue controls, voice bindings and existing runtime compatibility.

## RC543 – Visual Runtime Compatibility

- Capability-based OpenCV checks (including existing 5.x), preflight SFace API, explicit read-only environment diagnostics and YuNet output validation; no forced package replacement.

## RC542 – Session AV Evidence Reuse

- Opt-in RAM-only bounded visual scan reuse in unified review; invalidate on source, model or window plan changes; rerun acoustic and face review.

## RC541 – Unified AV Workspace

- Opt-in unified AV review in speaker workspace, confirmed anchors, bounded sequential CPU phases and read-only cue navigation.

## RC540 – Unified AV Identity Review

- Joint acoustic/face pair diagnostics, explicit modality conflicts and audio-only evidence; sequential CPU review CLI, no automatic writeback.

## RC539 – Cross-Scene Face Review

- Optional checksum-verified SFace CPU installation and read-only cross-window face similarity review, with bounded two-sample comparisons and no automatic role changes.

## RC538 – Visual Model Setup & Verification

- Optional YuNet/Light-ASD installer and verifier; checksum-pinned YuNet, staged official repository clone, preserve existing package versions, GUI default path discovery. No automatic role assignment.

## RC537 – Cross-Scene Character Label Audit

- Add read-only split/merged-label review candidates from independent acoustic evidence, and balance visible and audio-only target scheduling. No face re-identification or automatic assignment.

## RC536 – Incremental AV Evidence Reuse

- Reuse completed matching windows across changed scan plans, charge cached ASD calls against the logical budget, scan remaining regions only, and recompute current cue attribution. Expose actual new calls separately.

## RC535 – AV Evidence Rebinding

- Reuse cached AV diagnostics across cue text, label and row changes when the ordered scan plan and model/source fingerprint remain identical. Recompute current attribution and coverage; changed plans rescan.

## RC534 – Persistent AV Review Cache

- Opt-in, single-slot local diagnostic report reuse. Validate source metadata, cue snapshot, selected windows, model weights and upstream Python content; skip scan on exact cache hit. No saved portraits or voice samples; no automatic assignment.

## RC533 – Balanced AV Evidence

- Role-balanced visual sampling within the existing budget; reject incomplete face competitors before ASD inference; expose coverage and actual calls in the GUI report. No automatic identity or TTS changes.

## RC532 – Local Character Evidence Preview

- Bounded in-memory evidence thumbnails in AV report, timestamp checks and explicit unverified label. No persistent portraits or automatic assignment.

## RC531 – Character Evidence Profiles

- Read-only per-label AV coverage, report filtering, direct manual acoustic review and confirmed reuse of model paths. No portrait or automatic assignment.

## RC530 – Visual Speaker Review Workspace

- Opt-in GUI scan from current source/subtitles, bounded ASD and read-only cue navigation. Coverage counts, queue cancellation, stale-source/lock guards, repeated backend loading. No face reidentification, portraits, automatic assignment or real-model validation.

## RC529 – Audio-Visual Identity Review

- Read-only bridge from local AV associations to manually anchored acoustic review, including audio-only cues and label conflicts. No automatic identity or TTS changes.

## RC528 — Experimental audio-visual cue alignment
- Read-only fusion CLI, source-bound cue alignment, complete competitor coverage, raw-logit margin, audio-only fallback; never edits roles. No cross-scene identity or calibrated confidence.

## RC527 — Experimental Active Speaker CPU adapter
- Bounded sequential dense decoder; opt-in local Light-ASD CPU adapter with strict checkpoint loading, complete track/audio guards and raw score reports. No automatic role or voice assignment. Real model validation pending.

## RC526 — Experimental audio/visual motion diagnostics
- Opt-in --motion selects bounded dense bursts, measures lower/upper-face motion and audio RMS correlation, rejects invalid timestamps and missing audio. No active-speaker classifier or automatic role assignment.

## RC525 — Experimental scene-local visual tracklets
- Opt-in --track reports normalized boxes and anonymous spatial tracklets; mutual IoU matching, conservative breaks on suspected cuts, missing frames, ambiguous overlaps and gaps. No active-speaker or identity assignment.

## RC524 — Experimental visual speech probe
- Optional CPU YuNet face-presence CLI over supplied speech windows; bounded sampling, explicit missing/timestamp mismatch evidence, no speaker assignment.

## RC523 — Speaker binding navigation
- Filter speaker bindings by name, unbound TTS or unknown label; navigate to next cue without altering bindings. Visual speaker detection remains a proposal.

## RC522 — Interactive speaker workspace
- Show worker-specific progress and resource waiting states; protect speaker controls while queue is busy, and allow cancellation only for active speaker tasks. Refresh label statistics on relevant column changes.

## RC521 — Compact speaker workspace
- Hybrid PA2 + PA3: live label coverage, collapsible settings, manual review and voice management; explicit quick presets using existing options. No automatic experimental review.

## RC520 — Independent recognition timing isolation
- Separate explicit lazy engine construction from decode timing; retain cache-only lazy execution and existing budgets.

## RC519 — Measured-cost recognition execution
- Reorder selected independent verification windows by smoothed useful evidence per measured decode second after two real calls per group; exclude cache hits from timing, preserve bounded exploration and budgets.

## RC518 — Acoustic-ranked recovery replacements
- Rank deferred independent verification windows by existing speech coverage and duration; recycle invalid unused reservations within existing limits. Four new tests; 1148 expanded regression tests passed.

## RC517 — Recovery reservation reuse
- Reclaim unused independent verification reservations after stale candidates; refill within existing budgets.
- Preserve actual inference limits and deep mode. 1144 expanded regression tests passed.

## RC516 — Adaptive recognition execution

- Selective independent verification adapts execution order to observed confirmation/discovery outcomes, preserves reserved windows and hard budgets, bounds consecutive attempts after feedback. Five new tests; 1140 expanded regression checks passed.

## RC515 — Acoustic discovery priority

- Rank independent discovery windows by existing speech-map coverage and estimated duration; preserve 2:1 scheduling, budgets, deep mode and acceptance safeguards. No additional model calls. Five new tests; 1135 expanded regression checks passed.

## RC514 — Balanced independent recognition

- Interleave actionable confirmation and discovery in selective recall without increasing budgets. Preserve deep mode and acceptance rules.
- Five new tests; 1130 expanded regression tests passed.

## 18.0.6rc513 — Actionable Independent Recall Scheduling

- Honor actionable-candidate priority at independent ASR execution under selective budgets; avoid decoding candidates that cannot be inserted, preserve unresolved windows and skip unnecessary verifier preparation. Four new tests; 1125 expanded regression checks passed.

## 18.0.6rc512 — Exact Recognition Reuse

- Reuse accepted complete packed ASR evidence within a task for byte-identical PCM, matching relative layout, explicit language and decode options. Remap source timecodes and retain existing acceptance checks. Bound retained evidence to eight entries and 1 MiB serialized payload; do not cache incomplete or auto-language packs. Five new checks, 1109 expanded regression checks passed.

## 18.0.6rc511 — Bounded Recognition PCM Reuse

- Reuse up to 4 MiB of exact planning PCM for packed missing-dialogue recognition; skip previously proven digital silence within the same immutable stream. Preserve ASR input and timestamps.

## 18.0.6rc510 — Native Voice Lifecycle

- Explicitly close released VieNeu SDK instances under the model lock; clear stale inventory/thread state, handle cleanup failures, unify memory-pressure and production release. Add optional preset warmup to TTS benchmark. Pinned SDK already caches reference features; do not duplicate. Four new tests; 1071 expanded regression tests passed.

## 18.0.6rc509 — Adaptive TTS CPU Budget

- Respect lower CPU ceilings for warm VieNeu SDK instances, keep compatible instances on budget increases, report budget-triggered reload attempts. Three new tests; 1063 expanded regression tests passed.

## 18.0.6rc508 — Intelligent Audio Composition

- In alignment-off mode, track actual written clip intervals; avoid final peak scan for disjoint clips, retain full mixed peak scan for overlap (including cancellation). Preserve addition order and gain, bypass unity-gain multiplication. Four new PCM equivalence tests; 1060 expanded tests passed across two runs.

## 18.0.6rc507 — Streaming Clause Recovery

- Move compatible private clause WAVs and stream exact retained PCM ranges into combined audio without trimmed intermediate files. Preserve edge guards and original fallback. Three new tests; 1056 expanded tests passed.

## 18.0.6rc506 — High Efficiency Voice Pipeline

- Validate and atomically move compatible private synthesized PCM at unity tempo instead of copying; preserve existing fallback and checkpoint guards.
- Report skipped WAV copies and payload bytes. Five new tests; 1042 expanded tests passed.

## 18.0.6rc505 — Loaded Voice Inventory Guard

- Bind known subtitle-dubbing checkpoint inventory to native TTS inference; reload unbound or mismatched warm SDK before use, verify inventory before and after load, reuse matching warm SDK.
- Apply to ordinary synthesis, clause recovery and quality-review synthesis; cache-only recovery does not load a model.
- Seven new tests; 1037 expanded tests passed. Local inventory is not proof of native weights; unknown profile compatibility retained.

## 18.0.6rc504 — Voice Checkpoint Integrity & Performance Telemetry

- Revalidate reference audio SHA256 before known-inventory cache publication and final output; include reference identity in clause checkpoint keys and track borrowed clause files.
- Measure model inventory scan cost and reference verification time.
- 1013 expanded tests passed; native model and Windows acceptance pending.

## 18.0.6rc503 — Contextual Translation & Voice Checkpoint

- Preserve bounded completed-row context during sparse translation retries.
- Namespace dubbing checkpoints by local HF model inventory when available, hash selected references, and verify inventory before new cache publication and final output. Unknown inventory retains legacy compatibility; no proof of loaded model weights.
- 994 expanded regression tests passed; real model and Windows acceptance pending.

## 18.0.6rc502 — Media Workflow Safety

- Exclude completed translation rows from resumed request token budgets; emit restored progress.
- Verify selected voice bindings for all dubbing cues, including non-checkpoint unique cues; stop before post-synthesis filtering when cancelled.
- 980 expanded regression tests passed; no real model or Windows acceptance.

## 18.0.6rc501 — Speaker Resource Coordination

- Coordinate acoustic identity review model admission in GUI and CLI.
- Forward cancellation through built-in speaker VAD and local turn verification.
- 950 expanded regression tests passed; not production-certified.

# RC500 – Production hardening (partial candidate)

- Cancellable VAD cache waits in speech-first, gap recovery and dynamic visual checks.
- Explicit benchmark installation selection; duplicate report path rejection.
- Expanded regression: 935 passed; full suite and Windows/model acceptance incomplete.

# RC499 – Short Speech Recovery (experimental)

- Reuse real VAD context for short uncovered residuals and skip exact-zero residuals before alternate detection. See reports/RC499_SHORT_SPEECH_RECOVERY.md.

# RC498 – Actual Speaker Acceptance (experimental)

- Export observed post-application identity snapshot, score actual vs hypothetical corrections, and stratify by cue duration. See reports/RC498_ACTUAL_SPEAKER_ACCEPTANCE.md.

# RC497 – Adaptive Acoustic Analysis (experimental)

Kiểm chứng mẫu giọng nhỏ có điều kiện bằng VAD, chẩn đoán chênh lệch năng lượng vùng trong/ngoài VAD và ưu tiên mẫu thay thế. Xem reports/RC497_ADAPTIVE_ACOUSTIC.md.

# RC496 – Shared Acoustic Evidence (experimental)

- Coalesce concurrent exact VAD requests, protect cache clearing and reject malformed sample coordinates. See reports/RC496_SHARED_VAD.md.

# RC495 – Speech Quality Intelligence (experimental)

- Reuse existing offline Silero VAD to screen acoustic speaker samples and rank replacement candidates; expose speech evidence and keep manual approval. See reports/RC495_SPEECH_QUALITY.md.

# RC494 – Unified AI Workflow Completion (experimental)

- Lazy managed story model admission, cache-only recovery, unverified-service race protection and cancellation checks. See reports/RC494_UNIFIED_AI_WORKFLOW.md.

# RC493 – Adaptive AI Performance Director (experimental)

- Default to direct PCM diagnostics; lazy checkpoint identity preparation for subtitle/speaker review; full story artifact identity; owned Qwen request cancellation. See reports/RC493_ADAPTIVE_AI_PERFORMANCE.md.

# RC492 – Persistent AI Intelligence (experimental)

- Persistent PCM quality diagnostics and actual local model/runtime checkpoint identities for managed subtitle and speaker context review. See reports/RC492_PERSISTENT_AI_INTELLIGENCE.md.

# RC491 – Shared Qwen Resource Intelligence (experimental)

- Connect managed Qwen reviews to existing model admission and CPU budgets; lazy checkpoint-aware lifecycle and resource telemetry. See reports/RC491_SHARED_AI_RESOURCES.md.

# RC490 – Speaker Identity Acceptance (experimental)

- Conservative cross-profile conflict gate; full-source identity audit and schema 2 export. See reports/RC490_SPEAKER_ACCEPTANCE.md.

# RC489 – Adaptive Voice Profile Quality (experimental)

- Bounded PCM-screened replacement suggestions for problematic reference profiles; reuse prior quality metrics; export source-bound quality report from GUI. See reports/RC489_PROFILE_COMPLETION.md.

# RC488 – Speaker Signal Quality Gate (experimental)

- PCM quality diagnostics before embedding; reject DC-only, clipping and sparse signals; expose rejection reasons. See reports/RC488_SIGNAL_QUALITY.md.

# RC481 – Experimental Review Acceptance (experimental)

- Strict subtitle batch validation, speaker acoustic warning context, reviewed-source snapshots and audit export. See reports/RC481_EXPERIMENTAL_ACCEPTANCE.md.

# RC480 – Resumable Speaker Context Workspace (experimental)

- GUI listening review and bounded checkpoint. See reports/RC480_SPEAKER_WORKSPACE.md and RC480_REGRESSION.txt.

# RC479 – Contextual Speaker Review (experimental)

- Read-only Qwen dialogue review of exported speaker reports; acoustic conflict prioritization and exact-quote listening flags. 759 expanded regression tests passed. See reports/RC479_CONTEXTUAL_SPEAKER.md.

# RC478 – Rival-aware Speaker Identity Verification (experimental)

- Separate competing-speaker acoustic evidence from gender classification; isolate per-sample embedding failures. 751 expanded regression tests passed. See reports/RC478_SPEAKER_IDENTITY.md.

# RC477 – Selective Multi-Engine Evidence Fusion (experimental)

- Selective second verifier for Mandarin consensus; preserve original on conflicts or engine failures. 726 RC4xx tests passed. See reports/RC477_SELECTIVE_CONSENSUS.md.

# RC476 – Multi-Engine Recognition Director (experimental foundation)

- Shared task-local PCM evidence for packed/deep/independent recovery. 720 RC4xx tests passed. See reports/RC476_SHARED_PCM_EVIDENCE.md.

# RC475 – Unified Recognition Intelligence (experimental)

- Budget-aware subgroup salvage in packed and deep speech recovery, with reporting and native timecode protection. 715 RC4xx tests passed. See reports/RC475_UNIFIED_RECOGNITION.md.

# RC474 – Adaptive Speech Recovery (experimental)

- Silence-first independent planning, PCM-bounded residual reporting and manual review of adjacent repeated text. 708 RC4xx tests passed. See reports/RC474_ADAPTIVE_RECOVERY.md.

# RC473 – Acoustic Evidence Intelligence (experimental)

- Bounded independent gap verification, cache-first planning, budget-aware acoustic ranking and silence reporting. 705 selected RC4xx tests passed. See reports/RC473_ACOUSTIC_PRIORITY.md.

# RC472 – Resumable Subtitle AI Review (experimental)

- Bounded validated batch checkpoints, lazy managed runtime, explicit restore toggle, linguistic triage and checkpoint diagnostics. 702 selected RC4xx tests passed. See reports/RC472_SUBTITLE_CHECKPOINT.md.

# RC471 – Subtitle AI Approval Workspace (experimental)

- Recognition UI and explicit per-row approvals for text-only AI review; guarded edits, queue progress and three presets. 693 selected RC4xx tests passed. See reports/RC471_SUBTITLE_WORKSPACE.md.

# RC468 – Cross-Chapter Project Identity Memory (experimental)

- Optional project-scoped confirmed identity and alias retrieval in both local AI review paths; 680 selected RC4xx tests passed. See reports/RC468_PROJECT_IDENTITY_MEMORY.md.

# RC467 – AI Review Reliability (experimental)

- Selective independent verification, checkpoint fault tolerance, explicit skipped-target reporting and paired gold-label evaluation. 676 selected RC4xx tests passed. See reports/RC467_AI_RELIABILITY.md.

# RC466 – Scene AI integration (experimental)

- Scene-based local AI reader, two-pass agreement and exact citation validation, optional review of weak roles, restored UI, benchmark CLI. See reports/RC466_SCENE_AI.md.

# RC465 – Narrative Foundation (partial milestone)

- Revalidate narrowly scoped weak automatic roles against independent relational evidence.
- Add adjacent-turn review export; 647 selected tests passed. See reports/RC465_NARRATIVE_FOUNDATION.md.

# RC464 – Relational Narrative Evidence

- Add bounded request/transfer, addressed question/answer, and acknowledgement/reaction evidence to independent context fusion.
- 640 selected tests passed; one new corpus suggestion. See reports/RC464_RELATIONAL_EVIDENCE.md.

# RC463 – Direct Evidence Arbitration

- Prevent weak subject inheritance from conflicting with an independently named postposed speech tag across consecutive quotes.
- 630 selected tests passed; two real-corpus conflicts recovered. See reports/RC463_EVIDENCE_ARBITRATION.md.

# RC460 – Dynamic Character Presence

- Track a closed scene roster after explicit solitude; update from independently grounded entry/exit events and recover solitary speaker continuity.
- Invalidate closure for ambiguous arrivals, unknown turns, inconsistent departures or scene boundaries.
- 602 selected tests passed; four corpus outputs unchanged. See reports/RC460_DYNAMIC_PRESENCE.md.

# RC459 – Continuous Narrative Ownership

- Recover bounded continuous speech episodes using two independent named anchors, topic continuity and conflict guards.
- Classify explicit combined bell/system messages before attribution.
- 589 selected tests passed; one additional corpus suggestion. See reports/RC459_CONTINUOUS_NARRATIVE_OWNERSHIP.md.

# RC456 – Narrative Content Intelligence

- Recognize explicitly introduced single-sentence unquoted interior speech before attribution, preserving source offsets and subtype.
- Distinguish quoted terminology in adjacent definition question/answer prose.
- 552 selected tests passed; one additional real quote reclassified, no additional character roles.

# RC455 – Narrative Classification & Continuous Speaker

- Recognize explicit figurative quotes and nominal technique labels before attribution.
- Event-scoped continuity with independent solitude/thought anchors and conflict protection.
- 538 selected tests pass; one real quote reclassified, no new character roles. See reports/RC455_CLASSIFICATION_CONTINUITY.md.

# RC427 – Safe Model Management & Semantic Relationship

- Add explicit HF repository quarantine and restoration with validated local manifests and link guards.
- Add model and quarantine selection tables to Settings. No permanent deletion or automatic package removal.
- Recognize exact reversed possessive relationship clauses. 362 selected regression tests passed; default corpus outputs unchanged.

# RC426 – Explicit Entity Resolution & Model Audit

- Recognize explicit named descriptors in bounded speech introductions.
- Add read-only Hugging Face cache and Python package audit in Settings.
- 348 selected regression tests passed; named corpus proposals unchanged.

# RC425 – Deep Context Intelligence

- Recognize same-line explicit continuation bridges between quoted fragments, with independent outer-anchor and existing-role vetoes.
- Share bridge evidence with interaction graph; never cache mutable role vetoes.
- 340 selected regression tests passed; two additional named proposals in three corpora.

# RC424 – Narrative Quality & Reliability

- Recognize bounded speech predicate mở miệng; accept explicit named retrospective thought tags across one newline.
- Reject incomplete forward colon tag in actor pass even without subsequent quote.
- 324 selected regression tests passed; 7 additional named proposals across three corpora.

# RC423 – Unified Processing Optimization

- Reuse directional text-only clause evidence including negative results between attribution and interaction graph.
- Skip clause parsing on roles that this pass cannot change; cache only when graph is requested.
- Three corpus comparisons in three modes identical to RC422; 310 RC400+ tests passed.

# RC422 – Intelligent Dialogue Attribution

- Extend bounded explicit speech predicate and manner grammar in shared story_clause engine.
- 18 new corpus proposals; no previous attribution changed. 338 selected tests passed.

# RC420 – Dynamic Character Resolution

- Bounded titled-name and local pronoun resolution; explicit current-utterance ownership.
- Shared clause engine integration; no global alias merging.
- 305 selected tests passed; one additional corpus proposal.

## 18.0.6rc419 — Hybrid Semantic Intelligence

- Validate local AI citations against target-scoped narrative attribution clauses; skip unsupported requests.
- Add bounded colon-led action and expression attribution.
- 290 selected tests passed; 29 additional proposed identities on three development stories. No independent accuracy or real LLM acceptance.

# RC418 – Narrative Quality Audit

- Explicit speech and thought owner fixes; independent evaluation guard and read-only offset audit. See reports/RC418_NARRATIVE_QUALITY_AUDIT.md.

# RC417 – Confirmed Feedback Replay and Evaluation

- Exact-source opt-in replay and independent evaluation CLI; no automatic learning or default attribution change. See reports/RC417_FEEDBACK_EVALUATION.md.

# RC416 – Unified Narrative Evidence Workspace

- Lazy per-parse shared text evidence, legacy type invalidation, no change to default attribution. See reports/RC416_UNIFIED_WORKSPACE.md.

# RC414 – Scene State Intelligence

- Source-offset movement evidence and ordered scene resets in opt-in relationship graph. See reports/RC414_SCENE_STATE.md.

# RC413 – Narrative Perspective Intelligence

- Conservative independent thought subtype detection; excludes newly identified thoughts from opt-in interaction graph. Four new thought labels on third development corpus; no speaker or span changes. See reports/RC413_NARRATIVE_PERSPECTIVE.md.

# RC412 – Dynamic Relationship Graph

- Opt-in directed, scene-scoped relationship evidence and departure hints; separate recalled/observed targets from addressees. Default attribution unchanged on three development corpora. See reports/RC412_DYNAMIC_RELATIONSHIP.md.

# RC409 – Role Ownership & Feedback Validation

- Shared clause ownership/apposition evidence; validated manual feedback reader. Seven additional suggestions on third development corpus; see reports/RC409_ROLE_OWNERSHIP_FEEDBACK.md.

# RC408 – Narrative Intelligence Integration

- Shared directional clause evidence for attribution and interaction graph; explicit conflict propagation.
- Nine new suggestions across two development corpora; no existing assignment changes. See reports/RC408_NARRATIVE_INTEGRATION.md.

# RC407 – Unified Evidence Scoring

- Experimental evidence ranking, family deduplication, shared graph and scene snapshots. No new assignments on supplied novels; default unchanged. See reports/RC407_UNIFIED_SCORING.md.

## RC405 – Character Coreference Intelligence

- Reject grammatical prefixes in automatic character discovery.
- Add opt-in scoped pronoun evidence and diagnostic observer; no default attribution change from experimental pass.
- See reports/RC405_CONTEXT_COREFERENCE.md for corpus comparison and acceptance limits.

## RC404 – Scene Context Memory

- Add opt-in immutable scene evidence snapshots and bounded recency, independent of inferred attribution.
- Preserve default attribution; rejected forward period-tag assignment and unproductive pronoun inference.
- See reports/RC404_SCENE_MEMORY.md for corpus results and limitations.

## RC401 – Contextual Semantic Engine & Performance Director

- Added explicit postposed speaker identification and reused the bounded subject/action-chain validator.
- Kept experimental bounded pronoun coreference outside the default pipeline after zero corpus coverage gain.
- Select top three acoustic ranking windows without sorting all targets.
- See reports/RC401_CONTEXTUAL_SEMANTICS.md and RC401_TESTS.txt for actual coverage and acceptance limits.

## RC400 – Comprehensive Narrative Integration

- Added bounded retrospective speech ownership, named voice continuity and explicit subject/action introductions, with conflict and manual-role protection.
- Reuse one task-local independent identity index across four evidence passes; do not use newly inferred labels as anchors.
- Use prefix counts for exact PCM silence checks, retaining RC399 candidate order and boundary constraints.
- See reports/RC400_NARRATIVE_INTEGRATION.md for measured corpus coverage and acceptance limitations.

## RC399 – Scene & Dialogue Intelligence / Unified Processing

- Independent explicit speaker/recipient evidence before and after quotes, including bounded temporal introductions and vocal predicates.
- Prefer exact PCM silence near long recovery boundaries within existing chunk limit and budget.
- See reports/RC399_SCENE_DIALOGUE.md for measured results and limitations.

## RC398 – Smart Character Memory & Intelligent Workflow

- Bounded retrospective continuation and independent postposed speech evidence; preserve manual roles and conflicts.
- Split oversized residual targets before decoding to enforce 25-second context limit.
- See reports/RC398_TURN_MEMORY.md for corpus metrics and limitations.

## RC397 – Adaptive Task Director & Narrative Evidence Fusion

- Independent named speech/recipient evidence, no inferred-label anchors in new pass; conflict/manual protection.
- Skip advisory acoustic ranking when all recovery groups fit the budget; reject invalid duration claims.
- See reports/RC397_EVIDENCE_BUDGET.md for measured coverage and limitations.

## RC396 – Semantic Attribution & Processing Optimization

- Bounded named speech predicates with discourse prefixes, same-subject action chains and explicit recipients; conflicts remain pending.
- Index target windows for wordless ASR rows; preserve exhaustive word-level validation.
- See reports/RC396_SEMANTIC_ATTRIBUTION.md for measured coverage and limitations.

## RC395 – Dialogue Context & Processing Integration

- Independent paragraph-local postposed speech evidence; preserve manual roles and expose conflicting suggestions.
- Merge touching residual recovery intervals before minimum-duration filtering.
- See reports/RC395_DIALOGUE_CONTEXT.md for actual corpus coverage and limitations.

## RC394 – Smart Media Resources & Character Relationships

- Bounded local relative-title evidence; no global aliases or promotion of manual labels.
- Exact PCM zero detection in 32,768-frame blocks with cancellation and truncation protection.
- Real story coverage unchanged; see reports/RC394_RELATIONSHIP_RESOURCES.md.

## RC393 – Adaptive Recognition & Character Identity

- Explicit named voice and apposition evidence; clip residual recovery targets to actual PCM duration.
- See reports/RC393_IDENTITY_RECOVERY.md for scope and verification limits.

## RC392 – Intelligent Speech Recovery & Narrative Intelligence

- Guarded local attribution, SQLite feedback snapshots and explicit ZIP export.
- Merge overlapping speech recovery targets. See reports/rc392_release.md.

## RC391 – Intelligent Media Processing (shared Hybrid PCM)

- Reuse one task-local PCM file across SenseVoice, Paraformer and optional CTC during Hybrid recovery.
- Check source signature and cancellation before CTC and before publishing recovery candidates; clean temporary PCM on all exits.
- Preserve evidence thresholds, speaker checks, optional inference budgets and cache configuration. No new models or dependencies.
- See reports/rc391_release.md for scope and acceptance limitations.

## RC390 – Professional Workspace Finalization (preview lifecycle)

- Cancel preview extraction when timeline hides, source resets or application closes; refresh on show.
- Release source-specific image/waveform state and shut down preview executor on accepted close.
- Block new extraction while hidden or closed. No new dependencies or models.
- See reports/rc390_release.md for verification and remaining acceptance.

## RC389 – Workspace Performance & Resource Director

- Reuse immutable visible cue results for repeated viewport queries; invalidate on viewport, moving rows or cue-index changes.
- Reuse speech gap calculation for identical input snapshots; skip coverage calculation when speech evidence is empty.
- Avoid duplicate cue comparisons, unnecessary scrollbar range updates and repeated duration queries. No new dependencies or models.
- See reports/rc389_release.md for verification and remaining acceptance.

## RC388 – Smart Workspace Interaction

- Resolve active subtitle against actual selected rows; reject stale Qt current indexes.
- Consolidate explicit timeline selection into one inspector refresh; skip redundant seek at current position.
- Preserve existing mixer, session recovery and timeline transaction changes. No new models/dependencies.
- See reports/rc388_release.md for test scope and limitations.

## RC387 – Professional Workspace Integration: live mixer synchronization

- Exclude unavailable, nonseekable and ended tracks from gain allocation and narration ducking.
- Initialize all track sources before enabling synchronization; pause unavailable tracks.
- Preserve existing timeline, recovery and narrative safeguards. No new dependencies or models.
- See reports/rc387_release.md for acceptance limits.

## RC386 – Professional Video Workspace: session recovery

- Validate session snapshots before restoring; keep one last-known-good backup with atomic publication.
- Skip unchanged snapshots, preserve recovery files during restore and invalidate subtitle lookup caches.
- Guard restoration into nonempty workspaces; report backup use and recovery errors. No new dependencies or models.
- See reports/rc386_release.md for scope and limitations.

## RC385 – Professional Video Workspace (navigation)

- Optional playhead page-follow and jump to current playback time; suppress follow during subtitle drag.
- Adaptive millisecond/hour ruler and visible zoom percentage. Ignore zoom changes during provisional subtitle edits.
- Preserve RC384 narrative safeguards and existing model/dependency configuration. See reports/rc385_release.md.

## RC384 – Narrative Attribution Integrity

- Expand bounded unnamed actor veto to manner, speech/thought and negative/modal phrases; prevent synthetic clause boundaries from truncation.
- Apply guard before and after final evidence passes; preserve confirmed roles and source spans. No new dependencies or models. See reports/rc384_release.md.

## RC382 – Native TTS Signal Integrity

- Reject empty, nonnumeric and nonfinite native TTS samples before encoding; no waveform processing or silence gating.
- Stage WAV output, validate readable nonempty audio and publish atomically. Preserve existing files on error.
- Preserve the existing two-attempt limit for optional long-form signal verification. No new dependency or model.
- See reports/rc382_release.md for verification limits.

## RC381 – Speaker Context Overlap Guard

- Exclude overlapping cross-speaker cue intervals from group consensus and contextual/turn recovery, even when overlap metadata is incomplete. Preserve direct binary evidence policy.
- No new models or dependencies. See reports/rc381_release.md.

## RC380 – Adaptive Speech Map Cache

- Persist complete Speech-First VAD maps across task restarts. Validate PCM digest, detector settings, rescue mode, installed Faster-Whisper/ONNX Runtime/NumPy versions and VAD asset identity; bypass on unknown identity.
- Reuse both primary and alternate-audio scan evidence before the existing Whisper checkpoint lookup. Keep visual hints, speaker evidence and gap recovery unchanged.
- Validate sample counts and sorted disjoint intervals; protect cache with checksums and atomic publication. Respect cancellation and VNVOICE_DISABLE_VAD_CACHE. Separate best-effort quota: 32 MiB / 64 entries, 4 MiB per map.
- No model or dependency changes. See reports/rc380_release.md for acceptance limits.

## RC379 – Unified AI Runtime Handoff

- Reclaim idle tracked VieNeu engines before external-model memory admission; include private engines in idle cleanup.
- Guard nested external inference inside active TTS; retain warm leases with adequate memory and existing critical memory rejection.
- No new model or dependency. See reports/rc379_release.md for verification limits.

## RC378 – Unified Production Quality: WebVTT Integrity

- Escape literal subtitle payload in standard WebVTT exports; validate cue intervals and reject blank cue payloads or embedded blank lines instead of emitting broken blocks.
- Recognize reserved metadata blocks without dropping valid cue IDs beginning with NOTE, STYLE or REGION; reject invalid headers and missing end timestamps.
- Publish standard and timed WebVTT via same-directory temporary file and atomic replacement; retain existing target on failed publication and remove temporary files.
- Preserve word-start evidence and all model/dependency configurations. See reports/rc378_release.md for regression and remaining acceptance gates.

## RC377 – Precision Karaoke WebVTT

- Export native word-start timestamps in WebVTT alongside Enhanced LRC; preserve exact cue boundaries and fallback to line timing when evidence is incomplete. No forced alignment or invented syllable timing.
- Preserve millisecond evidence for VTT, retain centisecond validation for LRC. No new models or dependencies.

## RC376 – OCR Refinement Lazy Runtime

- Defer OCR reader creation and video decoding until an unresolved timing boundary actually needs observations. Reuse completed timing checkpoint without opening an OCR reader. Report whether a reader was loaded for refinement. No model or dependency changes.

## RC375 – Timeline Editing Integrity

- Preserve unsnapped cue intervals on zero movement; resolve final pointer position at release.
- Cancel provisional single/group edits when locking, hiding subtitle track, changing media or changing timeline data/duration.
- No new dependencies or models. See reports/rc375_release.md.

## RC374 – Narrative Multiline Continuity

- Recover bounded typographic dialogue starting on the immediately following line after an explicit speech or thought tag; preserve exact source spans and leave ambiguous cases untouched.
- Add cancellation checks for very long physical lines, quote classification and narration expansion; ensure progress cannot regress.
- No model or dependency changes. See reports/rc374_release.md.

## RC373 – Native TTS CPU Budget & Timing

- Apply admitted CPU thread budget to VieNeu ONNX at model construction; keep existing session until normal release.
- Measure model loading, synthesis and WAV save separately; add BENCHMARK_TTS.bat for cold/warm local measurement.
- Preserve dubbing and inference settings; no new models or dependencies. See reports/rc373_release.md.

## RC372 – Intelligent Speaker Identity Guard

- Verify the uncertain target before extracting anchor embeddings; reuse identical PCM embeddings within the task without counting duplicates as independent anchors.
- Verify up to two independent clean samples per competing speaker; abstain when available rival evidence cannot be checked within the existing 32-call budget.
- Preserve direct decisions, cue boundaries, speaker count, recognition and dubbing engines. No new models or dependencies.
- See reports/rc372_release.md for selected regression results and limitations.

## RC371 – Native ASR Grouped Verification

- Group adjacent selected uncertain cues for one Whisper invocation using actual contiguous PCM, not stitched audio.
- Preserve existing text and per-cue timing boundaries; ambiguous or merged outputs retain original cues. Respect existing optional inference budget.
- No model, dependency, or TTS changes; see reports/rc371_release.md.

## RC370 – Production Recovery Quality

- Vectorize nonzero-frame music gap scan while preserving exact activity intervals.
- Add offline before/after SRT recovery benchmark with per-reference-cue coverage, CER, and optional measured timing ratios.
- No inference or dependency change; see reports/rc370_release.md for limitations.

## RC369 – Recovery Checkpoint Compatibility

- Reuse RC368 checkpoint keys for five unchanged recovery/lyrics families when engine version is known. Other families remain release-scoped.
- Bump family epoch on semantic changes; no AI algorithm or dependency changes.

## RC368 – Reference Lyrics Review

- Optional TXT reference alignment to existing ASR cue times; manual review, separate SRT export, unresolved lines reported. No new model or inference. See reports/rc368_release.md.

## RC367 – Acoustic Evidence & Grouped Lyric Review

- Advisory spectral priority for Balanced recovery; no nonzero audio rejected by ranking.
- Group filtered residual lyric review using real contiguous PCM, with per-target checkpoints and existing budget.
- See reports/rc367_release.md for verification and limits.

## RC366 – Smart Recovery Performance (source candidate)

- Select Fast / Balanced / Deep for bulk missing-dialogue and lyric recovery; Balanced is preselected. Fast disables alternate/deep inference, Balanced limits deep recovery to 12 calls / 60 s context, Deep to 32 / 120 s; optional independent ASR only in Deep.
- Group nearby residual dialogue and lyric windows using real contiguous PCM, then project only into original target intervals. Preserve manual review and existing subtitle protection.
- Music recovery shares primary cache between modes, prioritizes primary groups, saves primary and alternate results separately, and spends budget only on actual decoding. Automatic original-audio vocal review uses the bounded Balanced policy.
- Report new inference calls, audio seconds, elapsed stage time, and unresolved/deferred ranges. Extend checkpoint eviction to new stages. No new dependencies.
- See reports/rc366_release.md for tests and remaining limitations.

## RC365 – Original Vocal Review

- Optional original-audio review of uncovered lyric windows after vocal recognition; separate checkpoint and manual approval.
- No change to dialogue or core TTS.

## RC364 – Offline Vocal Separation (experimental source candidate)

Opt-in local Demucs CPU subprocess in music/mixed ASR, isolated optional installation, validated vocal PCM and bounded cache, cancellation and progress. Preserve dialogue and imported-vocal workflows. See docs/RC364_VOCAL_SETUP.md and reports/rc364_release.md.

## RC363 – Music Subtitle Intelligence (candidate)

Add opt-in music/mixed ASR profiles, preserve repeated lyrics, support aligned external vocal stems, bounded non-VAD gap review with residual recovery, and evidence-based enhanced LRC export. Fix stale Portable RC312 release names and update two outdated regression fixtures. See reports/rc363_release.md.

## RC362 – Ultra-short Speech Recovery (candidate)

Allow 100–199 ms VAD-supported gaps in explicit deep review, including residuals and boundary-context VAD. Preserve existing subtitles and manual approval. See reports/rc362_release.md.

## RC361 – Provisional Speech Alignment (candidate)

Narrow independent ASR proposal bounds only with complete ordered token-start evidence and exact PCM edge silence; retain manual review and cache provisional bounds. See reports/rc361_release.md.

## RC360 – Persistent Speech Recovery (candidate)

Persist deep and independent residual-window results, including completed decodes without proposals. Reuse exact windows under the same audio/model/options identity; resume deferred independent windows without consuming new inference budget. Preserve manual review and provisional timing. See reports/rc360_release.md.

## RC359 – Independent Gap Review (candidate)

Use explicitly selected local Paraformer/SenseVoice for residual gaps after Whisper; manual review and provisional region timing, bounded 32 calls/120 seconds. See reports/rc359_release.md.

## RC358 – Adaptive Speech Discovery (candidate)

Prioritize sustained local quiet islands in mixed-level audio for bounded VAD rescue; add residual local-gain checks to explicit gap scanning. See reports/rc358_release.md.

## RC357 – Internal Speech Completeness (candidate)

Opt-in selective recovery now checks speech-supported gaps inside existing word timings, including confident rows. Require two matching insertion-only hypotheses before forwarding to existing CTC omission verification. Report planned, checked, unverified and budget-deferred counts. See reports/rc357_release.md.

## RC356 – Deep Dialogue Recall (candidate)

Retry empty VAD-supported automatic recovery under the opt-in high-recall budget, require confirmation before insertion. Bulk missing-region review adds a real-context residual pass and reports remaining VAD gaps. See reports/rc356_release.md.

## RC355 – Shared Recognition Interval Index (candidate)

Prune expired interval blocks in recognition planning and speaker evidence queries; preserve half-open boundaries and stable ordering. See reports/rc355_release.md.

## RC354 – Viewport Interval Index & Resource Telemetry (candidate)

Skip expired timeline blocks in dense overlapping cue sets while preserving paint order and moving rows. Reject inconsistent measured RAM telemetry, preserve missing optional metrics. See reports/rc354_release.md.

## RC353 – Speaker Overlap Sweep (candidate)

Reduce dense speaker overlap validation to a sorted sweep, preserving the existing conflict and word-free gap criteria. See reports/rc353_release.md.

## RC352 – Shared Acoustic Frame Statistics (candidate)

Reuse overlapping acoustic frame statistics during contextual speaker sample selection; preserve ranking and fall back for unaligned windows. See reports/rc352_release.md.

## RC351 – OCR Consensus & Checkpoint Integrity (candidate)

Baseline RC350. Build completed checkpoint cues once, reuse resulting rows; retain empty-result rescan. Consolidate consensus variant counting, confidence totals and best observed spelling into one traversal, preserving tie order. Reject Boolean and out-of-range confidence without float overflow; recover deeply nested JSON. 91 selected tests passed in 17.98s, including real Tesseract and FFmpeg tests. Active version verifier passed. No new dependencies or model inference changes. No measured end-to-end acceleration, full suite, Windows GUI, DPI or portable verification. Other roadmap items remain open.

## RC350 – Review Index & Timeline Geometry (candidate)

Index pending row shifts with prefix sums and binary search; avoid repeated overlap-gap scans and suffix copies; retain all moving timeline entries with duplicate row IDs. See reports/rc350_release.md.

## RC349 – Voice Evidence Integrity & Sample Deduplication (candidate)

Avoid scoring identical contextual voice windows repeatedly; verify source identity during reference inspection, deep ASR/speaker checks and preparation; reject reads shorter than decoder-reported frame count. See reports/rc349_release.md.

## RC348 – Active Version & Language Evidence (candidate)

Expose actual loaded version, package path and Python executable in Settings; avoid external stale bytecode when launching local source; commit auto ASR language only after a valid packed proposal. See reports/rc348_release.md.

## RC347 – Source Version Integrity (candidate)

Detect source upgrades, clear stale local bytecode once, validate actual package origin and release before GUI/worker startup. Add explicit repair diagnostics. See reports/rc347_release.md.

## RC346 – Adaptive Alternate Pack Planning (candidate)

Pack alternate acoustic views using their measured edge silence, preprocess each region once, skip unusable views before packing and retain the 25-second limit. See reports/rc346_release.md.

## RC345 – Adaptive Silence Pack Planning (candidate)

Reuse exact digital silence already present at region boundaries to reduce synthetic separators (200–600 ms), preserve source PCM and bounded alternate packs. See reports/rc345_release.md.

## RC344 – Word-Aligned Packed Dialogue Recovery (candidate)

Recover separate proposals from complete confident word alignments across packed regions, reject words touching artificial silence, and check cancellation while consuming lazy ASR output. See reports/rc344_release.md.

## RC343 – Smart Dialogue Evidence Reuse (candidate)

Avoid repeating identical packed inference when all primary proposals are rejected, bind pack checkpoints to actual PCM and decoding options, and avoid unnecessary PCM copies. See reports/rc343_release.md.


## RC342 – Acoustic Pack Planning (candidate)

Exclude exact digital-zero regions before pack construction; prioritize in-band acoustic evidence for automatic language detection, preserve every nonzero region and source timestamps. See reports/rc342_release.md.

## RC341 – Selective Missing Dialogue Retry (candidate)

Skip identical empty packed-ASR retries, validate alternate audio timebase and improve progress accounting. See reports/rc341_release.md.
## RC340 – Missing Dialogue Region Reuse (candidate)

Reuse validated individual packed-ASR proposals after pack membership changes for explicit languages; identify short caption-edge gaps as advisory only and report padded recognition duration. See reports/rc340_release.md.

## RC339 – Packed Missing Dialogue Review (candidate)

Batch bulk gap recognition into bounded audio packs, map timestamps conservatively, retry unresolved slices in packed form, and cache validated stage data. See reports/rc339_release.md.

## RC338 – Regional Review Continuation (candidate)

Distinguish unattempted from unresolved speaker review rows, resume unchanged unselected scopes in-session, remap pending rows after approved splits and reject auto language before launching GUI review. See reports/rc338_release.md.

## RC337 – Bounded Speaker Region Review (candidate)

Honor no-full-fallback in every review path; bound regional work to 32 windows/120 seconds, report deferred rows and use offset-based word matching. See reports/rc337_release.md.

## RC336 – Shared PCM Publication Integrity (candidate)

Reject source/target hardlink aliases, revalidate before publishing PCM, detect metadata-preserving source edits where ctime supports it, and refuse recovery from a changed source. See reports/rc336_release.md.

## RC335 – Encoder Sample Integrity & CPU Budget (candidate)

Isolate sample outputs, reject missing/empty sample files, bound sample filter threads, check cancellation and sanitize media duration. See reports/rc335_release.md.

## RC334 – Balanced Subtitle Repair & Refresh (candidate)

Remember ROI changes until OCR refresh is permitted; reuse exact repair crops with a bounded 8 MiB retained cache. See reports/rc334_release.md.

## RC333 – Timeline Waveform Integrity & Performance (candidate)

Unify waveform decoding, reject known incomplete media, validate exact cache bin counts and optimize single-bin PCM accumulation. See reports/rc333_release.md.

## RC332 – Speaker Evidence & OCR Region Integrity (candidate)

Reject malformed speaker embeddings, revalidate complete model/audio identity after hashing, and recover invalid OCR region history. See reports/rc332_release.md.

## RC331 – Voice Reference & Preview Validation (candidate)

Bounded vectorized reference edge detection and strict Preview cache shape validation. See reports/rc331_release.md.

## RC330 – OCR, Speaker & Preview Reliability (candidate)

Avoid unnecessary OCR checkpoint serialization, index shared timing boundaries, skip singleton speaker sorts, and recover malformed Preview cache. See reports/rc330_release.md.

## RC328 – Adaptive Inference Budget (candidate)

Skip disabled recovery, clamp VAD to PCM duration, avoid independent verification when no eligible additions, reject truncated PCM. See reports/rc328_release.md.

## RC327 – Recognition Recovery Deduplication (candidate)

Deduplicate overlapping speech evidence and exact recovery candidates, recover malformed regional cache, strengthen cancellation and PCM validation. See reports/rc327_release.md.

## RC326 – System Font Workspace (candidate)

Remove typography preset save/load/library UI and unused GUI handlers; retain native system font chooser, caption styling and legacy data. See reports/rc326_release.md.

## RC325 – Compact Recognition Status & Diagnostics (candidate)

Compact ASR/Hybrid completion messages, allow-listed diagnostics in quality history, report-only unresolved evidence flags and robust metric/history parsing. See reports/rc325_release.md.

## RC324 – Voice Reference & Checkpoint Integrity (candidate)

Content fingerprint for custom reference checkpoints, stronger reference metadata for audiobook, corrupt progress recovery and reduced repeated signal calculations. See reports/rc324_release.md.

## RC323 – Shared Audio & Music Integrity (candidate)

Shared audio source protection, full FFmpeg diagnostic inspection and reuse of magnitude data during music signal checks. See reports/rc323_release.md.

## RC322 – Intelligent Execution & Quality (candidate)

Bounded addressed dialogue solver and shared idle lease telemetry validation. No corpus coverage increase. See reports/rc322_release.md.

## RC321 – Deep Quality & Performance (candidate)

Independent story subtype persistence with additive SQLite migration, bounded multiline typographic quote recovery, source-span validation and ASR contextual interval ordering fix. See reports/rc321_release.md.

## RC320 – Unified Studio Completion

Compact vertical spacing controls, bounded long-text column cache, robust encoder sample metadata and media diagnostics. Limited candidate; see reports/rc320_release.md.

## RC319 – Intelligent Voice & Workspace

Mixer source-integrity validation, optional narration cache recovery, vectorized preview ducking. Limited source candidate; see reports/rc319_release.md.

## RC318 – Adaptive Recognition & Workflow Intelligence

Gap ordering validation, task-local evidence signature reuse, OCR timing normalization cache and single-speaker overlap fast path. Limited candidate; see reports/rc318_release.md.

## RC317 – Deep Workflow Intelligence

Shared PCM publication safety, linked cache bypass, malformed ASR/Sherpa evidence recovery and native FFmpeg reuse benchmark. Candidate; see `reports/rc317_release.md`.

## RC316 – Production Performance & Stability

Shared resource telemetry, malformed forecast protection and cancellation lifecycle hardening. Candidate only; full verification pending. See `reports/rc316_release.md`.

## RC315 – Smart Media Processing

Exact ROI visual detection cache, consolidated ffprobe checks, incomplete-source guard for subtitle removal. See `reports/rc315_release.md`.

## RC311 – Unified System Optimization

Shared story discovery, bounded OCR and speaker text reuse, indexed ASR–OCR overlap matching, Preview cache integrity. See `reports/rc311_release.md` and `reports/rc311_system_scope.md`.

## RC305 – Deep Offline Narrative Reasoning

Suy luận chủ thể từ cấu trúc câu, giới thiệu nhân vật và thẻ phát ngôn phía sau. Xem `reports/rc305_release.md`.

## RC299 – Intelligent Scene & Evidence Director

Đối chiếu lời đáp, chặn suy luận qua ranh giới cảnh, bảo vệ danh tính và giải thích bằng chứng. Xem `reports/rc299_release.md`.

## RC293 – Professional Workspace Integrity

Cache preview kiểm tra danh tính tệp, giảm truy vấn lặp thư viện giọng và mixer, tăng độ chặt danh tính cache model audiobook. Xem `reports/rc293_release.md`.

## RC292 – Production Audio Optimization

Tái sử dụng WAV PCM tương thích khi ghép nguồn hỗn hợp; kiểm tra số mẫu và thay đổi nguồn. Xem `reports/rc292_release.md` về phạm vi và giới hạn.

## RC291 – Precision Recognition Intelligence

Tái sử dụng kết quả phục hồi ASR chính xác trong tác vụ, cách ly cache CTC theo phiên model, tận dụng batch OCR chính khi hỗ trợ. Xem `reports/rc291_release.md` về kiểm thử và giới hạn.

## RC290 – Unified Adaptive Performance & Stability

Chính sách giữ model thích ứng, một timer VieNeu, tối ưu metadata Whisper, đo thời gian nạp OCR và báo cáo trạng thái lease. Bản mã nguồn kiểm thử kỹ thuật; xem `reports/rc290_release.md` để biết phạm vi và giới hạn nghiệm thu.

## RC289 – Efficient Model Lease

Giảm tạo timer lặp lại khi dùng lại Whisper/RapidOCR; giữ lồng tiếng RC282. Xem reports/rc289_release.md.

## RC288 – RC282 Dubbing Restoration

Khôi phục tác vụ lồng tiếng RC282, giữ typography RC287. Các cấu hình natural/sequential phải chọn lại chế độ. Xem reports/rc288_release.md.

## RC287 – Typography Geometry Cache

Cache bố cục chữ dọc và cải thiện xem trước mẫu. Xem reports/rc287_release.md.

# RC286 – Compact Natural Dubbing & Typography

Giữ tốc độ giọng mặc định, cân nhẹ tùy chọn, hai nút hỗ trợ cùng hàng, khoảng cách chữ dọc âm, hiệu chuẩn thời lượng và Gemini có duyệt. Xem reports/rc286_release.md.

# RC285 – Duration-Aware Dialogue Revision

Xuất câu nguy cơ cao, đọc đề xuất JSON để đối chiếu, không tự ghi đè phụ đề. Xem reports/rc285_release.md.

# RC284 – Natural Dialogue Preflight

Kiểm tra nhanh độ dài câu trước TTS, cảnh báo nguy cơ tăng tốc; xem reports/rc284_release.md.

# RC283 – Natural Dubbing & Compact Typography
- Default new GUI mode natural: maximum 1.30x fitting relative to selected base speed; bounded audio-only reflow ±350ms, padding/pause recovery, existing clause retry. Unresolved cues block export, previous output retained. Legacy adaptive 3x remains selectable; saved project policies unchanged. No automatic rewriting.
- Vertical word layout uses script-aware approximate glyph widths instead of full em per character. Still an estimate, not real font metrics. Horizontal layout and source text unchanged.
- Tests: 86 selected regression cases, cached synthetic PCM, existing FFmpeg rendering tests; no real VieNeu inference or Qt Windows validation. No full suite. No new dependencies.

## RC282 – Compact Position Workspace

Removed redundant anchor controls; retained X/Y and safe-area actions. Avoid repeated Unicode measurement during vertical auto-fit. See reports/rc282_release.md.

## RC281 – Professional Subtitle Design Director

Local typography preset library: search, preview, save, rename, duplicate, delete, import/export. See reports/rc281_release.md.

## RC280 — Smart Typography Preset Studio

Vertical row spacing, punctuation-aware column breaks, and portable style presets. See `reports/rc280_release.md`.

## RC279 – Precision Typography: Column Alignment

Căn đầu/giữa/cuối cột, ẩn tùy chọn đa cột khi không dùng. Xem reports/rc279_release.md.

## RC278 – Vietnamese Word Typography & Context Position

Chữ dọc theo từ tiếng Việt / ký tự Hán, vị trí trong tab Nội dung, trạng thái gọn. Xem reports/rc278_release.md.

## RC277 – Professional Typography & Layout Director

- Chữ dọc tự giảm cỡ chữ theo vùng hiển thị ước tính, giữ số cột và nội dung. Lưới chọn neo 3×3, lưu tùy chọn đường căn và vùng an toàn. Xem `reports/rc277_release.md`.

## RC276 – Adaptive Vertical Typography

- Chữ dọc tự chia 1–3 cột; chỉnh số cột tối đa, ký tự/cột, chiều đọc và khoảng cách. Preview và ASS dùng cùng kế hoạch chia cột; nội dung gốc giữ nguyên. Xem `reports/rc276_release.md` để biết giới hạn và kiểm thử.

# RC275 – Vertical Character Layout

- Actual upright top-to-bottom character column for any video aspect ratio. Preserves original text, timing and coordinates; ASS/burn-in use presentation copies. See `reports/rc275_release.md`.

# RC274 – Precision Preview Alignment

- Optional safe-area and center guides; optional drag snapping. See `reports/rc274_release.md`.

# RC273 – Vertical Subtitle Placement

- Six vertical-only placement options, retaining per-cue X and bounding Y within safe margins.

# RC272 – Smart Subtitle Position & Preview Engine

- Explicit safe-area correction preserves per-cue positions; Preview drag edits only the active selected cue; Preview uses stored center coordinates. See `reports/rc272_release.md`.

# RC271 – Intelligent Subtitle Design Workspace

- Context-sensitive subtitle effect controls, consistent color pickers/validation, reuse unchanged static overlay. See `reports/rc271_release.md`.

# RC270 – Smart Media & Audio Workspace

- Source status for standalone mixer and optional music in video Mixer Pro; early audio-stream validation; see `reports/rc270_release.md`.

# RC269 – Professional Context Inspector

- Preserve active Inspector tab on background Timeline refresh; compact cue actions and internal scrolling; live preview volume and mute state; narration file availability and size. See `reports/rc269_release.md`.

# RC268 – Dialogue Evidence Dashboard

- Compact speech inspector, evidence coverage, region navigation, scroll fallback, single-pass summary. See `reports/rc268_release.md`.

# RC266 – Smart Performance Control Center

- Surface classification stage timings and cache counters in Performance tab; separate stage and execution reports.
- See reports/rc266_release.md for scope and limits.

# RC265 – Deep Performance Intelligence

- Task-local timing and region cache counters for voice classification; export timing through speaker audit JSON.
- No inference policy changes. See reports/rc265_release.md.

# RC264 – Startup Guard & Performance Report Recovery

- Add static startup scope guard before GUI verification.
- Filter execution reports before applying history limit.
- See reports/rc264_release.md for limitations.

# RC263 – Startup Scope Recovery

Fix startup NameError in speaker split checkbox; see reports/rc263_release.md.

# RC262 – Unified Speech Evidence Engine

Cache VAD chính xác trong cùng tiến trình, giới hạn 256 mục / 1 MiB metadata ước tính; giữ riêng cấu hình và ranh giới mẫu, bổ sung telemetry. Xem `reports/rc262_release.md`.

# RC261 – Intelligent AI Resource Orchestration

Nạp phiên ONNX khi cần suy luận, dùng chung cache embedding chính xác giữa xác minh danh tính và sửa cụm, đồng bộ đường dẫn Portable; bổ sung cấu hình CPU vào khóa bằng chứng trực tiếp. Xem `reports/rc261_release.md`.

# RC260 – Unified Acoustic Runtime

Chia sẻ cache PCM gốc 16 kHz giữa ASR, Sherpa và phân loại chất giọng trong các đường hỗ trợ; giữ xử lý riêng cho bộ lọc, FFmpeg khác và AAC cần phục hồi. Xem `reports/rc260_release.md`.

# RC259 – Acoustic Performance Intelligence

Kiểm tra chất lượng PCM trước phân loại trực tiếp, từ chối mẫu không hợp lệ và không suy diễn đồng thuận từ tập mẫu thiếu; kiểm tra SHA-256 model theo khối. Xem `reports/rc259_release.md`.

# RC258 – Speaker Review & Adaptive Workspace

Thêm báo cáo phân vai trực quan, thống kê nhãn hiện tại, lý do từ chối từ lượt phân tích hợp lệ, điều hướng câu chưa rõ và xuất JSON. Sửa thứ tự áp dụng giới hạn Inspector khi đổi bố cục. Xem `reports/rc258_release.md`.

# RC257 – Persistent Workspace & Production Speaker Controls

Lưu kích thước panel theo bố cục, đồng bộ cấu hình phân vai hàng đợi. Xem `reports/rc257_release.md`.

# RC256 – Stable Dialogue Workspace & Speaker Controls

Khôi phục vị trí bảng lời thoại bên trái khi đủ chiều rộng; tùy chọn vị trí lưu lâu dài, bố cục thích ứng, chiều rộng cột ổn định. Tùy chọn sửa cụm thử nghiệm trong giao diện phân vai video, tách cache theo tùy chọn. Xem `reports/rc256_release.md`.

# RC255 – Adaptive Voice Sample Intelligence

Xếp hạng hai mẫu kiểm chứng lượt nói không chồng lấn theo độ phủ tín hiệu và mức RMS phân vị 20; giữ giới hạn 32 lượt ONNX. Xem `reports/rc255_release.md`.

# RC254 – Independent Voice Intelligence

Phân biệt vai cạnh tranh ở phần đệm timecode với lời nói thực tế bằng vùng VAD; chỉ chấp nhận nhãn trực tiếp mạnh, không bỏ qua người nói chồng lấn. Xem `reports/rc254_release.md`.

# RC253 – Unified Speaker Classification

Bỏ lượt kiểm chứng trùng, lưu mẫu embedding thất bại trong tác vụ, thống kê nguyên nhân chưa xác định ở tooltip trạng thái phân vai. Xem `reports/rc253_release.md`.

# RC252 – Intelligent Speaker Cluster Correction

- Experimental fully sampled multi-group split, 4–32 turns, strong-edge components with complete-link validation and PCM duplicate rejection.
- Correct nested interval lookup and reject empty queries.
- See reports/rc252_release.md.

# RC249 – Speaker Boundary Intelligence

- Review explicitly selected assigned cues while protecting locked and karaoke cues.
- Defer unresolved sparse regional verification rather than automatically transcribing the full source.
- See reports/rc249_release.md for verification limits.

# RC248 – Contextual Speaker Verification

- Binary voice recovery using three independent strong anchors, agreeing direct ONNX label and nearby Sherpa support on both sides; no additional inference.
- Shared policy in GUI and autonomous pipeline, consistent reason tooltips, checkpoint identity invalidation, three-policy audit with exact manually labeled subset metrics.
- Portable names synchronized. See `reports/rc248_release.md`.

# RC247 – Binary Voice Evidence Recovery

- Conditional recovery of short corroborated cues and paused cues with strong agreement across all sampled speech spans.
- Per-cue reasons and actual-model policy audit script. No new dependencies.

# RC246 – Adaptive Acoustic Intelligence

Adaptive alternate acoustic view, bounded local gain, separate speech evidence in reports; legacy regression fixtures updated. See `reports/rc246_release.md`.

# RC245 – Smart Dialogue Inspector

Thêm điều hướng vùng nghi thiếu trước/sau, tự cuộn Timeline giữ nguyên zoom, nhận dạng hàng loạt từ Inspector, thống kê độ phủ bằng chứng và tái sử dụng vùng VAD đúng nguồn khi quét bù. Xem `reports/rc245_release.md`.

# RC244 – Dialogue Evidence Workspace

Tối ưu truy vấn vùng lời nói VAD/Sherpa theo viewport, ưu tiên vùng nghi thiếu khi chọn, thống kê thời lượng bằng chứng và quét trực tiếp từ Inspector. Xem `reports/rc244_release.md`.

# RC243 – Recognition & Speaker Accuracy

- GUI chọn Q8 v1/v2, lưu lựa chọn và truyền biến thể cụ thể vào worker.
- Kiểm tra lại Nam/Nữ chỉ chạy ONNX trên vùng được yêu cầu; vẫn dùng ranh giới Sherpa.
- Thử nghiệm tách cụm embedding nhỏ, đầy đủ mẫu, không chồng lấn; tắt mặc định.
- Cache kết quả Sherpa phân biệt chế độ thử nghiệm.

## RC242 – Recognition Quality Simplification

- Rút gọn preset desktop, giữ API cũ và công cụ benchmark Batch. Sửa preset tự động để khôi phục recall_auto. Không thay engine. Xem reports/rc242_release.md.

## RC241 – Binary Evidence & Q8 Model Comparison (completion)

- Tách phân loại chất giọng khỏi đồng thuận cụm người nói; giữ kết quả trực tiếp đủ mạnh, không lan truyền nhãn yếu; cảnh báo cụm mâu thuẫn.
- Tùy chọn thử nghiệm Q8 v2 có SHA-256, giữ v1 mặc định; đối chứng bằng CSV tham chiếu; khóa cache/checkpoint theo model.
- Hồi quy 21 nhóm: 2613 đạt, 0 lỗi, 7 bỏ qua. Chưa xác nhận độ chính xác AI thực tế trên Windows.

## RC241 – Speaker Intelligence Pro

- Hồ sơ người nói dùng ECAPA-TDNN đa mẫu thay vì cao độ; giữ PCM gốc; phát hiện bằng chứng mâu thuẫn và không tự gán nhãn khi thiếu tin cậy.

# RC240 – Precision Dialogue Recovery

- Nhận dạng tại điểm timeline, nhận dạng vùng và duyệt bổ sung câu.
- Quét bù VAD hai lớp ở các khoảng chưa có phụ đề; giữ ngân sách ASR hiện có.
- Bảo vệ câu thật, câu khóa, giữ timecode từng câu; hỗ trợ thay câu mẫu.
- 15 test chuyên biệt đạt; hồi quy chia 21 nhóm: 2592 đạt, 0 thất bại, 0 lỗi, 7 bỏ qua.
- Lượt chạy tuần tự bị timeout; kết quả chính thức là các nhóm JUnit hoàn tất.
- Dữ liệu mẫu: reports/rc240_sample_analysis.json là phép rà soát WebRTC VAD chẩn đoán, không phải Silero hoặc ASR thực.
- Chưa nghiệm thu Windows/PySide6, model thật, Portable Offline; chưa xác nhận giảm tỷ lệ bỏ sót bằng transcript chuẩn.
- Phục hồi hình ảnh và âm thanh theo lộ trình cũ chưa triển khai trong RC240.

## RC239 – Professional Media Workspace

- Indexed viewport, PCM peak reduction, source-aware preview retry, proxy resolution selection, unity-gain export optimization.
- 2577 passed / 7 skipped; Windows runtime acceptance pending.

## RC238 – Adaptive Voice & Dubbing Intelligence

- Chuẩn hóa PCM 1x không qua FFmpeg khi tương thích; xuất nguyên tử, tái sử dụng TTS trong tác vụ không checkpoint, xử lý phản hồi dịch thiếu câu theo stack. 2570 test đạt, 7 bỏ qua; xem `reports/rc238_release.md` và `reports/rc238_pcm_ab.json`.

## RC237 – Advanced Recognition Intelligence

- Ngân sách retry dùng chung, bảo vệ checkpoint chưa hoàn tất, tái sử dụng handle WAV, kiểm tra PCM/điểm tin cậy; VAD bỏ qua cửa sổ PCM đúng bằng 0.
- OCR giảm hash lặp và cache mặt nạ theo ảnh chính xác; CTC tái sử dụng buffer, tra cứu vùng chọn; gợi ý giọng kiểm tra mâu thuẫn nhiều mẫu.
- Bổ sung telemetry UI, benchmark A/B thuật toán và 23 bài test mới; đồng nhất tên bản Portable. Không thêm dependency. 2.564 test đạt, 7 bỏ qua. Xem báo cáo RC237 về giới hạn Windows/model thật.

## RC236 – Portable Runtime Acceptance (cùng mốc RC236)

- Thêm `VERIFY_PORTABLE_RUNTIME.bat` và worker `model_smoke` trong EXE; kiểm tra TTS, ASR, Sherpa riêng từng tiến trình, có thời hạn, bằng chứng JSON và đối chiếu SHA-256 EXE/WAV. Dùng chung logic smoke với mã nguồn, kiểm tra waveform và giới hạn timecode. Chỉ báo smoke_passed; không chứng nhận ngoại tuyến, GUI, chất lượng hay phát hành.
- Worker nghiệm thu dùng profile riêng, dữ liệu media tạm, Hugging Face offline/cache đóng gói; buộc dùng FFmpeg/model Whisper/Sherpa trong bundle ở đường kiểm tra Portable. Chưa chứng minh không truy cập mạng bằng cách ly hệ điều hành.
- Tắt tự động nạp pytest plugin bên ngoài khi nghiệm thu. Tách kiểm thử cấu hình CPU khỏi lượng RAM thực, thêm kiểm thử giới hạn dưới áp lực RAM.
- Xem `reports/rc236_portable_runtime.md` và bằng chứng cùng thư mục. Không tăng dependency, không đổi thuật toán suy luận, không chuyển RC237 trước nghiệm thu RC236.

## RC236 – Acceptance & Verification Intelligence

- JUnit evidence, five-scale DPI smoke, isolated workspace data, source fingerprint and explicit non-certification of smoke results.
- See `reports/rc236_verification.md` for current evidence and incomplete full regression.

## RC236 – Recovery & Process Hardening (cùng mốc RC236)

- Durable SQLite voice-copy journal: recover after abrupt exit, verify SHA-256, restore missing committed copies from verified bytes, preserve all originals and never overwrite an unrelated destination.
- Recover pending settings at startup without overwriting a newer configuration; explicit recovery CLI for conflicts, disconnected destinations and retry.
- Atomic preferences write with unique temp file and fsync; library transaction lock across processes sharing a database.
- Windows Job Objects for audiobook/dubbing/speaker and both ACE-Step benchmark launch paths; create suspended and attach before resuming, keep kill-on-close handle in the owner process. Existing no-console requirement remains enforced.
- Packaged speaker and import-probe entry points use the shared worker dispatcher instead of starting another GUI. No new dependency or model.
- See `reports/rc236_hardening.md` for current test evidence and the exact remaining Windows/model/Portable gates. This is not RC237.

## RC236 – Unified Performance Foundation (cập nhật cùng mốc RC236)

- Parent/worker OS file admission shared by GUI, API and model scopes using the same data directory; supervised Python worker tickets with PID creation time and orphan watchdog.
- Preserve admitted CPU ceiling across the whole task; local empirical RAM headroom history with safe reclamation when supported by history.
- Compatible RapidOCR reader lease and explicit ONNX CPU threads; release OCR before hybrid ASR; bounded idle VieNeu model lifetime.
- Conditional whole-pipeline forecast using prior measured stages in the same project/configuration, never invent progress when data is missing.
- Background settings/library migration, preflight destination conflicts, staged copies, compare-and-swap DB updates, cancellation and rollback; preserve original files.
- See `reports/rc236_completion.md`. RC236 initial report remains in `reports/rc236_release.md` for comparison. No new dependencies or engine downloads; no RC236.1 or RC237 version bump.

## RC236 – Unified Performance Foundation

- Shared CPU/int8 Whisper lifecycle, admission CPU ceiling, measured phase ETA, cache counters, background voice library and regression repair. See `reports/rc236_release.md`.

# RC235 – Performance & Quality Acceptance

Tối ưu chấm sai số văn bản chính xác, kiểm tra số liệu benchmark và hỗ trợ nghiệm thu theo nhóm test độc lập. Xem `reports/rc235_release.md`. Chưa nghiệm thu Production toàn diện.

# RC234 – Intelligent Workspace

Trung tâm tác vụ thu thập dữ liệu nền; hiển thị thời gian chờ/xử lý thực; preset Cân bằng CPU giữ ngôn ngữ nguồn; kiểm tra tùy chọn trước khi áp dụng. Xem `reports/rc234_release.md`.

# RC233 – Adaptive Audio Intelligence

- Fix custom voice cache recovery signature handling, edge-only digital padding scan, cancellation propagation and incomplete overflow-tail rejection. 101 selected tests passed; native acceptance pending.

# RC232 – Deep Recognition Optimization

- Bounded per-instance evidence cache (including valid negative results), cancellation propagation, strict PCM reads in three recovery paths, rejection of overlapping independent-recovery groups, portable naming update. 89 selected tests passed; native acceptance pending.

# RC231 – Adaptive Resource Intelligence

- Bounded regional Whisper reuse across successful cue reviews, Eco/pressure eviction, model identity recheck during load, resource audit cache counters, portable executable naming correction. 103 selected tests passed; native AI and production acceptance pending. See reports/rc231_release.md.

# RC230 – Production Optimization

- Guard cache eviction and evidence locks against linked ancestors and Windows reparse points, including junctions on Python 3.11; reject boolean quotas. Audiobook automatic replay requires a verified source signature and rechecks cancellation before launching a replacement worker. 98 selected regression tests passed; full suite attempted but incomplete. See reports/rc230_release.md.

# RC229 – Unified Smart Workflow

- Single-query read-only history and resume lists; indexed SQLite history; atomic claim/start and cancel; owner-token checks in task runners and GUI audit; batch interruption pauses the queue and preserves completed results. 178 selected tests passed; synthetic history benchmark recorded separately. Native AI, Windows/DPI, full regression and Portable Offline acceptance pending.

# RC228 – Intelligent TTS & Audio Director

- Validate only the private fitted-cache snapshot (checksum, format, samples and measured overflow still required); cancellation in fitting/recovery and strict sample-read checks; reject non-finite cue boundaries before synthesis; protect registered voice reference metadata during checkpointed rendering. Report actual base synthesis, cache reuse, edge trimming and internal pause recovery in timing review. 109 selected tests passed; full native/AI benchmarks and Windows/Portable acceptance pending.

# RC227 – Precision Intelligence

- Complete word evidence before deferral; preserve disputed transcript content on single retry; indexed protected time intervals, bounded PCM zero checks, truncated PCM checks and versioned retry checkpoint. 94 selected tests passed; native benchmarks, full suite, Windows/Portable acceptance pending.

# RC226 – Adaptive Performance Engine

- Read-only single-flight periodic voice scan; stale snapshot rejection; execution wait/work timing; bounded ASR FFmpeg filter threads. 91 selected tests passed. Native Windows, full regression, model performance and Portable acceptance pending.

# RC225 – Performance & Smart Management

- Shared voice sync planning, ambiguity/unavailable guards, exact approval identity, reuse scan snapshot, avoid redundant voice combo rebuilds, validate cue boundaries. 55 selected tests passed; full native Windows and model benchmarks pending.

# RC224 – Voice Library & TTS Workspace

- Explicit missing-reference removal with identity and filesystem recheck, library status, remove standalone transcript subtitle tab, clarify TTS controls, reject nonfinite dubbing timing. 82 selected tests passed. Windows and native model validation pending.

# RC223 – Contextual Speaker Director

- Shared clean-turn sweep for pitch and embedding sampling; indexed non-overlapping sample selection; contiguous short same-speaker pitch samples. 85 selected tests passed, 1 skipped; Windows/native model validation pending.

# RC222 – Precision Recognition Intelligence

- Shared normalized word index for local/global exact timing, prefix-filtered candidate starts, bounded ambiguity checks and cancellation. 124 passed, 1 skipped in selected regression; native model and Windows validation pending.

# RC204 – Global & Local Timing Intelligence

- Add conservative offset/drift detection from unique exact ASR anchors, group conflict validation, compact review and checkpoint reuse. 73 selected tests passed, 1 skipped; native model and Windows validation pending.

# RC199 – Production Hardening

- Fix stale Portable executable verifier name and guard idle TTS reclaim when lifecycle metadata is absent. Acceptance schema 2 records source/installed versions and separates startup, regression and model smoke data profiles. Full regression: 2125 passed, 6 skipped, zero failures. Windows/native-model/Portable acceptance pending.

# RC198 – System Simplification & UX Refinement

- Reuse shared evidence lock for Sherpa refinement cache misses; avoid PCM byte copy for hashing; summarize batch states in one pass and wrap heading. 75 selected RC180–198 tests passed; focused suite 127 passed, 1 skipped (overlapping suites). Native model and Windows acceptance pending.

# RC197 – Intelligent Batch Production

- Pause batch on typed TTS memory pressure; preserve completed jobs and leave remaining jobs queued. Validate queue structure before executing and clear stale completion metadata on retry. 104 selected tests passed. Manual resume; native Windows/model acceptance pending.

# RC195 – Compact Video Workspace

- Rút gọn chỉ dẫn Timeline và ghi chú giao diện; giữ hướng dẫn chi tiết.
- Cho phép nhãn lựa chọn xuống dòng.

# RC194 – Intelligent Document & Audiobook Studio

- Logarithmic audiobook seek; shared chapter body digest; reject invalid segment indices before hashing and recheck source/reference on checkpoint audition. 87 selected tests passed. Windows/native model acceptance pending.

# RC193 – Natural Dubbing & Precision Synchronization

- Reuse open WAV for overflow validation, preserving cursor; accumulate exact peak on non-overlapping PCM writes instead of rescanning full track; retain mixed-track peak scan for explicit overlap mode. 109 selected regression tests passed. Native VieNeu/Windows and end-to-end benchmark pending.

# RC192 – Intelligent Speaker Director

- Exact waveform/model keyed refinement embedding cache; lazy extractor loading, atomic bounded best-effort cache, unchanged merge rules. 129 selected tests passed, 1 skipped. Native Sherpa/Windows acceptance pending.

# RC191 – Precision Recognition Completion

- Task-local private PCM fingerprint reuse, cancellation and change detection, hash telemetry. 157 selected tests passed; native model and Windows acceptance pending.

# RC190 – Visual Restoration & Removal Completion

- Avoid full-frame copy and comparison on owned Pro export frames; keep legacy fallback and preview behavior. 71 selected tests passed. Native Windows and full-video benchmark pending.

# RC189 – Unified Runtime & Resource Intelligence

- Batch dubbing uses RC188 worker; physical RAM tier, proactive idle TTS release on 8GB class, extended child RSS reporting. 113 selected tests passed. Native model, Windows and full suite acceptance pending.

# RC188 – Lightweight Dubbing Runtime

- Isolate source GUI dubbing/review, preserve original pipeline, release TTS before final ASR/merge, suppress temporary TTS history, correct stopped progress and report worker tree RSS. Selected regression 226 passed; final worker tests 5 passed. Windows/native model acceptance pending.

# RC187 – Professional Video Editor Completion

- Verify packet PTS before attaching proxy, preserve seek when proxy invalidates, reject incomplete persistent thumbnail cache. Expanded regression: 135 passed. Windows and real model acceptance pending.

# RC185 – Speaker & Dubbing Completion

- Reuse Sherpa sample plan; deduplicate overlapping same-speaker pitch intervals; validate WAV identity; expose combined dubbing speed warning.
- Selected regression: 161 passed, 1 skipped. Windows and real model acceptance pending.

## RC182 – Recognition Workflow Simplification

Bỏ đề xuất nguồn chỉ dựa metadata khỏi GUI; giảm probe và trích ảnh lặp khi tìm vùng, gộp cập nhật gợi ý và kiểm tra model. 39 test chọn lọc đạt sau chỉnh sửa GUI cuối; hồi quy mở rộng chưa hoàn tất, một lỗi OCR gián đoạn đã qua kiểm tra lại nhưng chưa rõ nguyên nhân. Xem docs/RC182_SOURCE_WORKFLOW_VI.md và reports/RC182_VALIDATION.md.

## RC181 – Intelligent Recognition Optimization

Chỉ mục khoảng OCR/ASR, tối ưu tìm ứng viên CTC, đọc PCM theo nhu cầu và kiểm tra ngân sách trước khi đọc PCM. 165 test chọn lọc đạt; hồi quy rộng chưa hoàn tất. Xem docs/RC181_RECOGNITION_OPTIMIZATION_VI.md và reports/RC181_VALIDATION.md.

## RC180 – Performance & Workflow Optimization

Cache PCM xuyên tiến trình, tránh đọc PCM thừa khi cache hit. 368 test chọn lọc đạt; hồi quy toàn hệ thống chưa hoàn tất. Xem reports/RC180_VALIDATION.md.

## RC179 – Intelligent Workspace Completion

Timeline audiobook chỉ đọc và phát theo chương; proxy Preview thử nghiệm với kiểm tra metadata, bảo toàn nguồn. Hồi quy cuối 2046 đạt, 6 bỏ qua. Xem docs/RC179_INTELLIGENT_WORKSPACE_VI.md và reports/RC179_VALIDATION.md.

## RC178 – Backlog Completion & Production Hardening

Cache bằng chứng ASR chống suy luận trùng giữa các tiến trình; timeline cấp chương trong manifest audiobook; kiểm tra inventory VieNeu Turbo Portable. Xem docs/RC178_BACKLOG_COMPLETION_VI.md và reports/RC178_VALIDATION.md.

## RC177 – Production Acceptance & System Completion

Sửa cấu hình Batch, preflight API key, cờ ẩn console benchmark, PATH FFmpeg và tên Portable không nhất quán. Cập nhật kiểm thử lịch sử và smoke GUI. Thêm VERIFY_PRODUCTION.bat với báo cáo nghiệm thu và probe model thật tùy chọn. Suite đầy đủ 2025 đạt, 6 bỏ qua, 0 thất bại; kiểm tra Windows/model thật chưa đạt điều kiện môi trường. Xem docs/RC177_PRODUCTION_ACCEPTANCE_VI.md và reports/RC177_VALIDATION.md.

## RC176 – Unified Runtime & Resource Intelligence

Bảo vệ model trong scope đang chạy; giới hạn CPU worker theo admission của cha; dùng chung thread hints; cache bằng chứng ASR kiểm tra lại khi miss dưới model scope. 384 test chọn lọc đạt. Xem docs/RC176_UNIFIED_RUNTIME_VI.md và reports/RC176_VALIDATION.md.

## RC175 – Visual Restoration Intelligence

Phục hồi nền theo ngữ cảnh, mặt nạ cục bộ, bảo vệ đầu ra và sửa đường lưu proxy Windows. Xem docs và reports RC175.

## RC174 – Professional Video Workspace

Waveform PCM vector hóa, giữ tổng quan khi pan/zoom, tránh cache RAM kết quả thumbnail thiếu. Proxy H.264 thử nghiệm độc lập, không thay nguồn dự án. 340 test chọn lọc đạt; chưa nghiệm thu GUI Windows hoặc proxy editing hoàn chỉnh. Xem docs/RC174_PROFESSIONAL_VIDEO_WORKSPACE_VI.md và reports/RC174_VALIDATION.md.

## RC173 – Document Production Optimization

Chia đoạn thích ứng nội dung (thử nghiệm, mặc định tắt); sao chép và băm SHA-256 cùng một lượt; ước tính thời gian theo nhịp xử lý; phục hồi worker cho bản sửa nếu nguồn, bản sửa và mẫu giọng không đổi. 332 test chọn lọc đạt, chưa nghiệm thu model thật/Windows. Xem docs/RC173_DOCUMENT_OPTIMIZATION_VI.md và reports/RC173_VALIDATION.md.

## RC172 – Precision Timing & Natural Dubbing

Cân bằng mốc audio trước phục hồi khoảng lặng thích ứng; hợp nhất chính sách tempo ngữ điệu giữa kiểm tra và xuất; báo cáo sample span PCM, tốc độ lọc kết hợp. 378 test chọn lọc đạt. Chưa nghiệm thu model thật/Windows. Xem docs/RC172_PRECISION_TIMING_VI.md và reports/RC172_VALIDATION.md.

## RC171 – Speaker & Acoustic Intelligence

Đối chứng embedding Sherpa chọn lọc, nạp model phụ theo nhu cầu, tối ưu kiểm tra khoảng chồng lấn và kiểm chứng thời lượng lời thoại VAD. Hồi quy mở rộng 318 test đạt; nhóm phân vai 155 đạt, 1 bỏ qua (có trùng test). Chưa nghiệm thu model thật/Windows. Xem docs/RC171_SPEAKER_ACOUSTIC_INTELLIGENCE_VI.md và reports/RC171_VALIDATION.md.

## RC170 – Recognition Acceptance

Kiểm tra timecode từ trong Batch, benchmark Foreground/Smart Hybrid và cổng nghiệm thu tốc độ/RAM/chất lượng. 306 test chọn lọc đạt; OCR thật mẫu nhỏ chưa tăng tốc, giữ chế độ thử nghiệm. Xem docs/RC170_RECOGNITION_ACCEPTANCE_VI.md và reports/RC170_VALIDATION.md.

## RC169 – Adaptive Narration & Content Cache

Cache audio xuyên tài liệu tùy chọn, kiểm tra nội dung/giọng/hồ sơ model và SHA-256, giới hạn 1 GiB, giữ ưu tiên tạo lại thủ công. 298 test chọn lọc đạt. Chưa nghiệm thu model thật; xem docs/RC169_CONTENT_CACHE_VI.md và reports/RC169_VALIDATION.md.

## RC168 – Adaptive Memory & Production Performance

Theo dõi RSS tại checkpoint đoạn TTS mới, tái khởi động worker tối đa một lần khi đủ RAM; bổ sung đo TTS/kiểm chứng/ghép audio, giảm kiểm tra tín hiệu lặp. 138 kiểm thử chọn lọc đạt. Chưa nghiệm thu model thật/Windows. Xem `docs/RC168_ADAPTIVE_MEMORY_PERFORMANCE_VI.md`, `reports/RC168_VALIDATION.md`.

## RC167 – Intelligent Audiobook Editing Workspace

Sửa từng đoạn, lưu bản sửa JSON riêng, nghe WAV checkpoint đúng nội dung/giọng, tái sử dụng audio gốc cho đoạn không đổi. Kiểm tra hash chương và đoạn, bảo toàn đầu ra nguyên bản. 132 kiểm thử chọn lọc đạt; chưa nghiệm thu GUI Windows/model thật. Xem `docs/RC167_AUDIOBOOK_EDITING_VI.md` và `reports/RC167_VALIDATION.md`.

## RC166 – Narration Quality & Adaptive Memory Intelligence

- Kiểm tra tín hiệu/thời lượng audiobook tùy chọn, báo cáo mật độ ký tự và đối chứng Whisper chọn lọc.
- Tự tiếp tục worker một lần khi RAM phục hồi, không chạy lại yêu cầu tái tạo đoạn.
- 143 kiểm thử chọn lọc đạt; chưa nghiệm thu model thật, GUI Windows hoặc toàn bộ suite.

## RC163 – Professional Video Workspace & Document Structure Intelligence

- DOCX: đọc theo thứ tự XML, giữ bảng và tiêu đề Heading 1, không lặp ô gộp; dùng cùng bộ đọc cho trích văn bản, xem trước và audiobook.
- EPUB: ưu tiên thứ tự spine, giữ ranh giới đoạn và tiêu đề h1; bỏ mục lục điều hướng riêng, giữ các tài liệu nội dung ngoài spine. TXT/PDF nhận thêm tiêu đề chương tiếng Trung; tránh nhận nhầm tiền tố từ tiếng Anh.
- Timeline: cache 128 khung hình theo nguồn, dấu thời gian và mốc chính xác; tái sử dụng giữa viewport chồng nhau. Giữ thumbnail tổng quan khi ảnh chi tiết chưa sẵn sàng.
- 92 kiểm thử chọn lọc đạt. FFmpeg thật: 5 thay vì 8 lượt trích trong mẫu hai viewport chồng nhau. EPUB kiểm thử mô phỏng, chưa nghiệm thu GUI/model thật. Không thêm dependency.

## RC162 – Document Production & Memory Intelligence

- Phân tích và chuẩn hóa đường xử lý Tài liệu; xem trước không lặp tiêu đề, cảnh báo bản rút gọn.
- PDF trích xuất lớp chữ và OCR trang không có chữ theo tùy chọn, giữ thứ tự, cache trang thành công, OCR toàn PDF xuất TXT. Không âm thầm bỏ trang chưa đọc được.
- Checkpoint chương có SHA-256 nội dung và audio; giữ chương đã xác minh, chỉ phục hồi phần thiếu/hỏng. Tính tiến độ theo toàn bộ số đoạn.
- Worker audiobook độc lập tùy chọn (mặc định bật khi chạy mã nguồn Python); dùng một tiến trình cho cả cuốn, kết thúc thu hồi bộ nhớ worker. Giám sát RSS và hỗ trợ hủy.
- Xuất WAV/MP3 trực tiếp từ các đoạn thay cho WAV ghép trung gian. Giảm ghi lặp manifest, giữ WAV từng đoạn làm nguồn phục hồi.
- Khống chế chuỗi liền quá dài khi chia đoạn; tách khóa cache cho trường hợp thay đổi kế hoạch chia đoạn.
- Xóa phụ đề tái sử dụng metadata nguồn giữa tự chọn chế độ, thiết lập encoder và xuất, không phục hồi OCR/OpenCV hay Temporal Median.
- 157 kiểm thử chọn lọc đạt; PDF hỗn hợp 3 trang được kiểm chứng OCR thật. Chưa nghiệm thu VieNeu/Sherpa/Windows GUI. Không thêm dependency.

## RC161 – Precision Dubbing & TTS Memory Protection

- Kiểm tra RAM trước/sau nạp và trước suy luận TTS; tạm dừng có checkpoint khi thiếu RAM, không tải lại liên tục.
- Thu hồi TTS nhàn rỗi trước ghép audio dài; cache đối chứng transcript.
- Adaptive dubbing cân bằng lịch phát trước khi chọn câu tái tổng hợp theo cụm.
- Hiển thị tạm dừng do RAM. 117 kiểm thử chọn lọc đạt; chưa nghiệm thu Windows/model thật.

## RC160 – Contextual Translation Intelligence

- Bổ sung ngữ cảnh liên kết ID, người nói và bản dịch đã có; giới hạn ngữ cảnh và kiểm tra ngân sách trước khi gọi API.
- Phong cách lồng tiếng có ngân sách âm tiết tiếng Việt mềm và cảnh báo nguy cơ câu dài. Không tự cắt nội dung hoặc thay đổi timecode.
- Cache bản dịch hoàn thành tùy chọn, mặc định tắt; khóa theo chính sách RC160, tái sử dụng tối đa 7 ngày kể từ lần lưu.
- Báo cáo chất lượng cho dịch tự động; giữ nguyên kiểm tra ID, metadata, khóa vai và checkpoint.
- 142 kiểm thử chọn lọc đạt; chưa nghiệm thu Gemini/VieNeu/Sherpa thật hoặc GUI Windows. Không thêm dependency.

## RC159 – Speaker Identity & Voice Output Control

- Thêm tick Sử dụng giọng phân vai, mặc định bật với thiết lập cũ. Tắt để dùng duy nhất giọng chung và bỏ qua biến thể cảm xúc, không sửa bảng vai. Lưu tùy chọn UI.
- Áp dụng chung cho tạo audio, đo TTS, tạo lại từng câu và fingerprint. Tên file phân biệt hai chế độ; cache vẫn theo nội dung và giọng thực tế.
- Cấu hình tự động/hàng loạt có tick riêng; giữ phân vai khi xuất một giọng, tương thích cấu hình cũ.
- Tự gán giọng chỉ tính lượt sử dụng của vai đang hoạt động, giữ binding vai cũ. Không đổi thuật toán Sherpa.
- 101 kiểm thử chọn lọc đạt, gồm FFmpeg thật với TTS giả lập.

## RC158 – Unified Timing Authority

- Thêm schema timing_authority v1 cho Hybrid reconstruct và báo cáo TTS, tách mốc hiển thị OCR, mốc ASR ước lượng và mốc phát TTS đo được; không gán nguồn không biết.
- Cân bằng audio chủ động ngay khi cần trên 1,30×, tìm lịch khả thi giảm tốc độ cực đại bằng tìm kiếm nhị phân có giới hạn; giữ trần 3× và dịch mốc tối đa ±350 ms. Không thay nội dung hoặc mốc phụ đề gốc.
- Hiển thị tổng hợp vùng lệch trên 150 ms và vùng chưa có bằng chứng trong hộp duyệt Hybrid.
- 192 kiểm thử chọn lọc đạt. Cập nhật test RC155 để phản ánh chính sách cân bằng chủ động, giữ các ràng buộc đầu ra và kiểm thử FFmpeg thật. Không thêm dependency.

## RC157 – Adaptive Hybrid Intelligence & Dubbing Reflow

- Phục hồi Hybrid: chỉ gọi Paraformer cho các vùng SenseVoice đã xác nhận speech và khớp văn bản chuẩn hóa. Không hạ điều kiện chấp nhận hai engine. Ghi số vùng bỏ qua, giữ bằng chứng âm tính; giữ giới hạn ngân sách và yêu cầu xác nhận cũ.
- Lồng tiếng Thông minh: sau khi rút khoảng lặng và thử phục hồi câu, nếu vẫn vượt 3×, tự phân bổ lại mốc audio trong phạm vi ±350 ms, ưu tiên giữ mốc cũ; không đổi phụ đề, nội dung, độ dài video hoặc cho phép chồng tiếng. Báo cáo mốc dịch trong kiểm tra và xuất. Nếu không đủ khoảng trống, giữ checkpoint và dừng an toàn.
- 175 kiểm thử hồi quy chọn lọc đạt, trong đó có mẫu audio tổng hợp 2,23 s/0,60 s dùng FFmpeg thật. Chưa nghiệm thu model thật, GUI Windows hoặc toàn bộ suite. Không thêm dependency.

## RC156 – Adaptive Batch Recognition

- Thêm chế độ Whisper theo lô thử nghiệm, batch 2–4 theo model, thời lượng, CPU và RAM sau nạp model. Giữ Speech-First nếu bật phủ lời; không thay đổi mặc định.
- Kiểm tra kết quả, fallback toàn bộ về tuần tự khi có lỗi, bảo toàn model và không ghép kết quả một phần; ghi telemetry và checkpoint theo chế độ.
- Benchmark so sánh adaptive → batch có cờ riêng, không công nhận batch nếu thực tế bị bỏ qua.
- Giảm thao tác phân tích Foreground không cần thiết, giữ chính sách OCR và lồng tiếng RC155.
- 186 kiểm thử chọn lọc đạt; chưa nghiệm thu model thật hoặc GUI Windows.

## RC155 – Foreground Subtitle & Adaptive Dubbing Intelligence

- Bổ sung OCR Foreground 8 FPS thử nghiệm: so khớp chính xác hai mặt nạ sáng, kiểm tra viền tối, gom tối đa sáu mẫu liên tiếp; đọc hai đầu, chỉ tái sử dụng nội mẫu khi cả hai đồng thuận với điểm OCR ≥ 0,95. Tự đọc từng mẫu khi không đủ bằng chứng; không dùng mẫu suy diễn để miễn kiểm chứng ASR. Cache và báo cáo riêng. Các chế độ OCR hiện có giữ nguyên.
- Lồng tiếng Thông minh (mặc định GUI mới): giữ nguyên mốc bắt đầu, rút khoảng lặng số để hướng tới 1,30×, thử phục hồi theo cụm đối với câu cần trên 1,60× khi phù hợp, sau đó tự căn tốc độ từng câu tối đa 3×. Không tự sửa bản dịch hoặc kéo dài video. Giữ chế độ An toàn 1,30×, kiểm tra audio sau FFmpeg và bảo vệ đầu ra cũ nếu không thể khớp.
- Báo cáo tốc độ thực tế sau căn chỉnh; đánh dấu câu trên 1,30× để nghe kiểm tra. Tích hợp chế độ mới vào quy trình tự động.
- Sửa bốn lỗi hồi quy RC154 khi telemetry RAM thiếu trường total/RSS; giữ bảo vệ RAM khả dụng và không bịa số liệu.
- 137 kiểm thử chọn lọc đạt, gồm các lỗi tái hiện từ RC154. OCR thật trên video mẫu giảm 32 xuống 28 lượt nhưng thời gian tăng từ 0,8254 lên 0,9302 giây. Không tuyên bố tăng tốc thực tế. Không thêm dependency hoặc model.

## RC154 – Global Resource Director

- Điều phối khóa model trong tiến trình; giới hạn luồng preview khi AI hoạt động hoặc chờ, theo dõi lượt cấp tài nguyên và thời gian chờ.
- Bảo vệ RAM ở ngưỡng 512 MiB; thu gom rác một lần tại biên tác vụ trước khi từ chối, không tự hạ model hoặc tắt chương trình khác.
- GUI tự chờ khóa liên tiến trình tối đa 60 giây, hiển thị trạng thái, hỗ trợ hủy; API vẫn từ chối ngay. Không tự chạy lại tác vụ đã ghi đầu ra.
- Cache PCM single-flight, chống timer hết hạn cũ thu hồi lease mới; điều chỉnh thread cho worker/ONNX.
- Không thêm dependency. Xem báo cáo kiểm thử và giới hạn nghiệm thu.

## RC153 – Real Model Acceptance

- Mở rộng harness nhận dạng RC145: đo stage/RAM/CPU, model RapidOCR cục bộ, chính sách workspace tùy chọn.
- Suite nhiều clip, cold process, log theo job và so sánh chất lượng nghiêm ngặt từng lần; median tốc độ từng clip.
- Bổ sung stage_profile cho báo cáo GUI RC152; giữ thuật toán và dependency.
- Nghiệm thu OCR thực tế mẫu tổng hợp; chưa benchmark model ASR/Hybrid thật hoặc GUI Windows.

## RC152 – Unified Recognition Workspace

- Một bộ chọn nguồn và một nút bắt đầu; ẩn cài đặt ASR khi trích phụ đề mềm.
- Chuẩn hóa cấu hình Nhanh/ONNX và tập trung chính sách Hybrid, giữ model đã chọn.
- Nhật ký hiệu năng tự động cho ASR, Hybrid, tìm ROI; không thêm dependency.
- Giữ xác nhận thay phụ đề và xem xét Hybrid. Chưa nghiệm thu model thật/Windows; xem reports/RC152_VALIDATION.md.

## RC151 – Smart Hybrid Optimization

- Smart Hybrid: 8 FPS, bounded dynamic grouping, selective PTS refinement.
- Strong exact visual agreement can waive weak-word-only Whisper retries; no OCR text injection.
- Share optional inference budget with explicitly requested selective Hybrid recovery, lazy model load, safe budget deferral.
- 223 selected regression tests passed; see reports for limitations.

## RC150 – Adaptive Inference Director

- Shared actual optional inference budget for lean Whisper, Sherpa and CTC; preserve deferred evidence and exact cache.
- Report actual engine calls and elapsed cost. Explicit full CTC remains available.
- 177 selected regression tests passed. See reports/RC150_VALIDATION.md for limitations.

## RC149 – Recognition Pipeline Overhaul
- Thông minh/Cân bằng + kiểm tra phủ lời: một hàng đợi phục hồi theo bằng chứng VAD và câu nghi vấn, thay đường đối chứng mở rộng RC148. Không tự nhận dạng lại khoảng nghỉ không có bằng chứng VAD; không xác nhận chúng là im lặng.
- Tối đa 4 lượt Whisper bổ sung mỗi phút nguồn (làm tròn lên, tối đa 120); ngân sách tổng thời lượng đầu vào 25% nguồn (sàn 4 giây, trần 180 giây), ngân sách thời gian xử lý 50% thời lượng nguồn (sàn 10 giây, trần 180 giây). Kiểm tra trước khi khởi tạo lượt mới; không ngắt giữa inference. Cache hit không tiêu ngân sách inference.
- Một lượt retry câu nghi vấn; tối đa hai lượt cho khoảng trống có ứng viên hợp lệ. Dừng khi lượt đầu trống/không hợp lệ; lưu vùng chưa xác nhận. Không tự tải Sherpa kiểm chứng trong chế độ chọn lọc nếu người dùng chưa chọn engine độc lập.
- Không tạo bản PCM giảm nhiễu/dải giọng/stereo toàn nguồn khi dùng đường chọn lọc. Lọc cục bộ, giữ số mẫu và PCM gốc.
- Hybrid GUI Thông minh/Cân bằng không tự chạy bước phục hồi đa engine bổ sung sau ASR; giữ đề xuất rà soát. OCR 12 FPS RC148 và căn chỉnh được giữ nguyên.
- Telemetry từng giai đoạn, báo cáo số lượt thực tế và ngân sách. Chính xác/Speech-First vẫn giữ đường chuyên sâu; không thêm dependency.
- 219 kiểm thử hồi quy chọn lọc đạt. Chưa nghiệm thu model thật/Windows 11. Xem reports/RC149_VALIDATION.md.

## RC148 – Dynamic Visual Recognition
- OCR động theo nhóm, lưới 12 FPS, cache ảnh chính xác và tái sử dụng mẫu có biến thiên sáng đồng đều dưới ngưỡng bảo thủ.
- OCR gợi ý vùng dò VAD bổ sung có giới hạn trước ASR; không truyền văn bản OCR làm prompt.
- Mở rộng cửa sổ PTS tối thiểu cho lưới dày; kiểm thử hồi quy 277/277 đạt.

## RC147 – Speech & Background Intelligence
- Phân tích phổ âm học, lọc dải tần cục bộ cho VAD bổ sung.
- Ngân sách ngữ cảnh Whisper dùng chung, sửa giới hạn tích lũy theo giai đoạn.
- 173 test chọn lọc đạt; xem reports/RC147_VALIDATION.md.

## RC146 – Unified Recognition Intelligence
- Ngân sách Sherpa/CTC và cache CTC dùng chung.

## RC145 – Recognition Performance & Acceptance
- Telemetry Whisper gồm thời gian nạp model, số lượt và thời gian inference kể cả iterator.
- Cache chính xác xuyên giai đoạn đối chứng; kiểm tra PCM im lặng nhanh hơn.
- Benchmark offline ASR/OCR/Hybrid, so sánh cùng nguồn và phụ đề chuẩn, hash model chính.
- 197 test chọn lọc đạt; xem reports/RC145_VALIDATION.md.

## RC144 – Deep Hybrid Recognition
- OCR thích ứng 8 FPS + tinh chỉnh PTS chọn lọc; chế độ Nhanh không chạy phục hồi Hybrid bổ sung.
- Bản đồ bằng chứng OCR–ASR, bảo vệ số liệu, báo cáo ngân sách phục hồi và thống kê giao diện.
- 196 kiểm thử chọn lọc đạt; chưa benchmark model thật. Xem reports/RC144_VALIDATION.md.

## RC143 – Precision Timecode Intelligence
- Căn chỉnh đuôi PCM im lặng, CTC chọn lọc, dùng chung model CTC, bảo toàn nội dung lồng nhau.
- 146 test đạt, 1 bỏ qua; xem reports/RC143_VALIDATION.md.

## RC142 – Adaptive Acoustic Intelligence
- VAD bổ sung có ngân sách, Beam/gain thích ứng theo cụm, ưu tiên kiểm chứng vùng VAD.
- Model lease sửa câu, kiểm tra nguồn và xem trước kế hoạch.
- 238 test chọn lọc đạt; xem reports/RC142_VALIDATION.md về phạm vi và giới hạn.

## RC141 – Intelligent Recognition Director
- Thống nhất chiến lược ASR, kiểm chứng chọn lọc, tải Whisper khi cần, giữ từ khóa khi retry.
- 179 test hồi quy chọn lọc đạt; xem reports/RC141_VALIDATION.md để biết giới hạn và tồn đọng.

## RC140 – Exact Region Recognition Reuse
- Reuse recognition results within the same adaptive audit for identical PCM reader, sample interval, gain and channel. Retain separate raw/filtered/stereo evidence.
- Skip stereo ranking for mono-only inputs; retain bandpass fallback.
- 168 focused regression tests passed. See reports/RC140_VALIDATION.md.

## RC139 – Unified Quality & Performance
- Cache TTS verification transcripts by audio content and model metadata; lazy-load Whisper on misses.
- Extend optional Vietnamese TTS verification to batch; preserve disabled legacy fingerprints.
- 128 focused tests passed. See reports/RC139_VALIDATION.md.

## RC138 – Workflow Completion: TTS export verification
- Extend optional Vietnamese ASR review to interactive dubbing export; block publication of flagged clips and preserve previous output.
- Verify selected clips after clause recovery; include quality setting in fingerprint and count optional verification work in progress.
- 132 focused tests passed; see reports/RC138_VALIDATION.md for scope and remaining backlog.

## RC137 – Resource Director: boundary efficiency
- Reuse a single fresh RAM snapshot for task admission and diagnostics; record profile.
- Avoid importing TTS service during idle reclamation and release.
- Respect Windows process CPU affinity when optional psutil supports it.
- Reuse FFmpeg preview thread budget and cache decorator signatures.
- 145 focused tests passed; see reports/RC137_VALIDATION.md.

## RC136 – Completion & Quality Review
- Extend compact event progress to independent recall and CTC recovery.
- Optimize OCR/ASR fusion comparison with bounded normalization cache and ordered interval early stop.
- Update stale off-mode overlap test to verify warning and actual permitted render.
- 143 focused tests passed; full regression incomplete. See reports/RC136_VALIDATION.md.

## 18.0.6rc135 — Compact Smart Progress

- Report contextual group totals, current source pass and audio interval; count planned audit work across gap and sentence checks.
- Display fractional percentage and concise shared status; avoid redundant widget updates.
- No additional ASR inference; see reports/RC135_VALIDATION.md for limitations.

## 18.0.6rc134 — Dubbing & Casting: conservative voice consensus

- Reject contradictory qualified voice profiles and conflicting combined role labels; retain manual bindings.
- Veto strong opposing classifier windows and conflicting eligible direct cue votes.
- Support neural acoustic labels in speaker mode rendering; see reports/RC134_VALIDATION.md.

## 18.0.6rc133 — Acoustic recognition: insertion recovery

- Recover agreed insertion-only candidates with local Chinese CTC evidence, preserving final timing and cue metadata.
- Reuse evidence checkpoints; retain unconfirmed candidates and report recovered counts.
- See reports/RC133_VALIDATION.md for limitations and remaining backlog.

## 18.0.6rc132 — Professional Video Workspace: group live preview

- Preview shifted group captions and karaoke without committing edits; stop pending preview on release or cancellation.
- Move selected group with arrow keys via existing atomic validation and undo.
- See reports/RC132_VALIDATION.md for remaining backlog and limitations.

## 18.0.6rc131 — Adaptive Dubbing: measured fit reuse

- Reuse validated measured FFmpeg cue fitting across review and render with content-addressed cache, checksums and bounded cleanup.
- Shared measured overflow validation and review cache statistics.
- See reports/RC131_VALIDATION.md for remaining backlog and limitations.

## 18.0.6rc129 — Recognition Performance Director

- Regional independent ASR and CTC evidence checkpoints, keyed by PCM, model metadata, engine/version and region (plus text for CTC).
- Lazy loading of independent and CTC models on cache miss.
- Monotonic inference and stage timing telemetry; cache cleanup includes contextual and independent/CTC evidence files.
- No new dependencies; no change to recognition acceptance thresholds.

## RC128 – Adaptive Acoustic Routing

- Region-based stereo routing, bounded in-memory decode reuse and telemetry.
- See reports/RC128_VALIDATION.md for scope and limitations.

## RC127 – Subtitle Completeness Intelligence

- Contextual grouped gap verification with isolated fallback; insertion-only within-cue omission review; decode and cache telemetry.
- See reports/RC127_VALIDATION.md.

## RC126 – Deep Audio Intelligence

- Adaptive stereo gap verification and per-view recall checkpoints.
- See reports/RC126_VALIDATION.md for scope and limitations.

## RC123 – Independent Recall Verification

- Confirm unresolved Whisper candidates using installed independent Sherpa ASR, preserving timestamps and existing cues.

## RC118 – Compact full-width source actions

Restore direct source buttons, compact height, equal columns, full-width recovery. Preserve RC117 functionality.

## RC117 – Compact Source Tools & Dubbing Audit

- Gom ba công cụ bảo trì nguồn vào menu phụ nhỏ.
- Sửa số thứ tự câu trong báo cáo xung đột và kiểm tra độ dài kế hoạch.
- 39 kiểm thử tập trung đạt; chưa nghiệm thu GUI Windows.

## RC116 – Dubbing Conflict Audit

- Count all overlapping unaligned cue pairs, report maximum overlap and number of conflicting cues.
- Report subtitle-window and available-slot overflow independently; off-mode review reports unchanged alignment speed.
- Add cancellation checks and regression tests for overflow protection.

## RC115 – Shared PCM & Dubbing Safety

- Reuse ASR PCM for emotion and prosody analysis.
- Warn about overlapping audio in unaligned dubbing review.
- 45 focused tests passed; full regression pending.

## RC114 — Smart Audio Audit

- Kiểm tra giải mã audio toàn bộ, phát hiện SBR và chuẩn hóa có điều kiện trong batch.
- Lưu báo cáo checkpoint, kiểm tra chữ ký bản chuẩn hóa, quét cảnh báo trong toàn bộ log.
- Bổ sung nút kiểm tra audio nguồn, giữ nguyên chế độ mặc định cũ.

## RC113 – Smart Media Compatibility

- Explicit audio normalization and optional batch checkpoint stage.
- Invalidate caption cache on undo/redo.
- See reports/RC113_VALIDATION.md for scope and limitations.

## RC112 – Group Timing & Bilingual Safety

- Dời nhiều câu trong menu Biên tập Timeline, kiểm tra khóa, biên video, thứ tự và chồng lấn.
- Bảo toàn liên kết nguyên ngữ/bản dịch khi dời câu; một thao tác hoàn tác.
- Dời toàn bộ tôn trọng khóa và cập nhật liên kết.
- 70 kiểm thử tập trung đạt; xem reports/RC112_VALIDATION.md.

## RC109 – Integrated Media Production

- Đồng bộ Mixer Pro và tốc độ/căn khớp TTS từ Video Editor sang sản xuất tự động.
- Theo dõi chữ ký nhạc nền, kiểm tra track âm thanh và thời lượng trước khi xuất bản.
- 49 kiểm thử tập trung đạt; xem reports/RC109_VALIDATION.md.

## RC107 – Precision editing (partial scope)

See reports/RC107_VALIDATION.md for changes, tests and outstanding work.

## RC106 – Casting Review & Batch Translation

Mixer Pro, cảnh báo gán giọng, giải thích cảm xúc, dịch Gemini tự động có checkpoint. Xem reports/RC106_VALIDATION.md.


## RC104 – Auto Production Controls & Flexible Caption Wrapping

- Chuyển cụm Âm thanh xuống dưới khu Biên tập video/Xuất file.
- Giảm kích thước tab Nội dung / Phụ đề trong Inspector.
- Đổi icon Dừng tác vụ và Nghe đầu ra.
- Đồng bộ kích thước hai nút Xử lý tự động và Xuất video.
- Thêm nút **Tùy chọn xử lý tự động…** và lưu cấu hình cho pipeline chạy từ đầu tới cuối.
- Mở rộng tùy chọn căn dòng phụ đề: ưu tiên 2 dòng, ưu tiên 3 dòng, số dòng tối đa, ưu tiên dấu câu.


## RC103 – Compact Audio Panel & Subtitle Flow

- Loại bỏ điều hướng Biên tập/Xuất file dạng tab ở workspace video; chỉ giữ một nút dài **Âm thanh** dạng thu gọn bên dưới vùng Biên tập video.
- Chuyển **Xuất file** xuống cuối khu Biên tập video.
- Bỏ nút **Sửa câu** ở thanh Timeline; giảm thao tác trùng lặp.
- Đổi nút **Dừng sau đoạn** thành **Dừng tác vụ** và thay icon cho cả **Dừng tác vụ** và **Nghe đầu ra**.
- Bổ sung điều khiển **Xuống dòng** cho phụ đề: Tự động thông minh, Giữ nguyên dòng, Cân 2 dòng, cùng giới hạn ký tự tham chiếu.
- Cải thiện hiển thị tab Thuộc tính/Phụ đề, giảm cảm giác chật và lệch.

# RC102 – Compact Workspace & Navigation

- Nhóm Âm thanh căn trên, bỏ ép chiều cao bằng nhau, bố trí lại giọng và tốc độ.
- Điều hướng Biên tập / Âm thanh / Xuất file bằng các vùng hiển thị riêng, giữ dữ liệu và trạng thái panel.
- Nguồn video nút dài; Inspector ưu tiên kiểu chữ, vị trí thu gọn, X/Y cùng hàng.
- Cập nhật VERIFY_GUI; xem reports/RC102_VALIDATION.md.

# RC101 – Clean Inspector & Audio Workspace

- Bỏ nút trùng thanh đầu, chuyển xuất video về trang Xuất file.
- Inspector có tab Phụ đề; gom vai/giọng và TTS về Âm thanh.
- Kéo phụ đề trực tiếp theo tỷ lệ khung hình, ghi lịch sử khi thả.
- Xem reports/RC101_VALIDATION.md.

# RC99 – Smart Editing Workspace

- Bố cục danh sách lời thoại thích ứng ba vùng, menu AI nhanh, tên dự án và nút tái tạo câu trong Inspector.
- Giảm cập nhật Timeline khi chỉ chọn câu; bảo vệ thao tác thêm/xóa khi khóa.
- Kiểm tra hàng đợi và trì hoãn đặt tên đầu ra đến khi kiểm tra nguồn thành công.
- Xem reports/RC99_VALIDATION.md về giới hạn và kiểm thử.

# RC98 – Refined Video Workspace (tinh giản giao diện)

- Một thanh công cụ Timeline; menu Biên tập và Lớp / tùy chọn thay các nút ít dùng.
- Thanh trên Nguồn, Thiết lập, Xử lý tự động, Xuất video. Ẩn dải tab thiết lập; mở nhóm theo menu.
- Preview và Inspector tinh giản, giảm nhãn trùng, giữ mọi thao tác hiện có. Không bổ sung dependency.
- Kiểm thử hồi quy: 1551 đạt, 6 bỏ qua, 0 lỗi. Xem reports/RC98_REFINED_VALIDATION.md; chưa nghiệm thu GUI Windows.

# RC98 – Redesigned Workspace (bản sửa giao diện)

- Bỏ bốn nút chuyển nhanh trùng chức năng; đưa thao tác câu vào Timeline, menu chuột phải; Thuộc tính theo đối tượng, vùng nguồn có thể thu gọn.
- Lớp lời nói độc lập từ kết quả Speech-First, kiểm tra nguồn, nghe vùng và đề xuất bổ sung câu nguyên ngữ.
- Hiện nguyên ngữ liên kết ở chế độ chỉ đọc; tạo lại TTS một câu theo UUID và cache, ghép lại track.
- Xử lý tự động dùng hàng đợi Production có checkpoint; thêm cấu hình Speech-First. Chưa tự dịch Gemini trong chuỗi này.
- Không thêm dependency. Xem reports/RC98_REDESIGN_VALIDATION.md về phạm vi và giới hạn.

# RC98 – Intelligent Production Studio (nâng cấp từng phần)

- Lưu dấu kiểm chứng track lồng tiếng và liên kết giọng qua phiên làm việc; cảnh báo khi xuất track đã lỗi thời.
- Báo cáo cấu trúc phụ đề, thống kê câu ngắn, khoảng trống và chồng lấn; không tự sửa câu.
- Benchmark đọc ASS/SRT và bổ sung P95 timecode. Xem reports/RC98_VALIDATION.md để biết phạm vi và tồn đọng.

# RC97 – Professional Video Workspace

- Timeline là trung tâm chỉnh sửa; bảng phụ đề mặc định ẩn, mở bằng Danh sách câu. Bảng vẫn là nguồn dữ liệu Qt để giữ UUID và quy trình RC96.
- Preview bên trái, Inspector câu thoại bên phải, có thể thu gọn độc lập; splitter Qt chuẩn tự chuyển dọc khi cửa sổ hẹp. Vị trí chữ có nút thu gọn riêng. Thanh truy cập nhanh mở Nhận dạng / Dịch, kiểu chữ, âm thanh và xuất.
- Inspector hỗ trợ tìm câu theo nội dung không dấu hoặc #số câu, nghe đoạn nguồn theo timecode, duyệt vai/giọng, thêm/xóa, chỉnh sửa và các chức năng kiểm tra/căn chỉnh cũ.
- Timeline có lớp tùy chọn Vai theo câu, màu ổn định theo nhãn đã gán; không phải vùng VAD hoặc phân đoạn người nói độc lập.
- Không thêm thư viện; xem reports/RC97_VALIDATION.md. Chưa nghiệm thu GUI Windows, chưa hoàn tất Inspector đa đối tượng và kiến trúc lưu trữ độc lập.

# RC96 – Unified Dialogue Architecture (foundation)

- ID riêng cho câu thoại trong workspace Video, lưu trong bản tự lưu phiên và giữ khi sửa/sắp xếp/hoàn tác; câu mới hoặc kết quả ASR mới có ID mới. Phiên cũ tự bổ sung ID, không sửa định dạng SRT/ASS.
- `DialogueRecord` bất biến là ảnh chiếu dùng chung cho Timeline và adapter Cue của các tác vụ AI; bảng Qt vẫn là nguồn dữ liệu chính. Chỉ mục thời gian tìm phụ đề đang phát theo biên [start, end), giữ thứ tự ưu tiên cũ khi chồng lấn; cập nhật khi model đổi.
- Guard kết quả bất đồng bộ có thêm ID; giữ liên kết phụ đề nguyên ngữ khi chỉ sửa lời dịch và timecode không đổi. Không tự tạo liên kết mới cho câu chưa có bằng chứng. Nạp phụ đề theo lô, chỉ làm mới bảng giọng một lần.
- Kiểm tra fingerprint nội dung/timecode/giọng/cấu hình khi TTS hoàn tất; cảnh báo trước khi xuất với track lồng tiếng đã tạo trong phiên không còn khớp. Giữ nguyên file đầu ra và cache TTS hiện có.
- Không thêm dependency, không thay đổi lớn bố cục Qt. Xem reports/RC96_VALIDATION.md. Đây là bước nền tảng, chưa chuyển toàn bộ lưu trữ, khóa vai/cảm xúc và checkpoint sang ID mới, chưa có tạo lại TTS từng câu.

# RC95 – Semantic & Acoustic Intelligence

- Speech-First: tách theo dấu câu hoặc bằng chứng đổi người nói; ghép mẩu 1–2 ký tự chỉ khi timestamp từng từ đầy đủ, cùng người nói, khoảng nghỉ tối đa 350 ms và câu ghép tối đa 6 giây. Không tự điền chữ thiếu. Chế độ cũ không đổi.
- Bảo vệ timecode đã căn chỉnh khi thay đổi làm mất bằng chứng người nói; giữ CTC tùy chọn và báo cáo coverage.json.
- Menu Kiểm tra / Căn chỉnh → Nhận dạng lại câu được chọn (nguyên ngữ): Whisper offline trên đúng vùng 0,2–25 giây, xem và xác nhận trước khi sửa chữ, giữ timecode; yêu cầu chưa gán vai và không có bản dịch liên kết. Tận dụng PCM cache nếu bật.
- Không thay đổi layout chính hoặc thêm thư viện. Xem reports/RC95_VALIDATION.md.

# RC94 – Speech-First Recognition Engine

- Hai chế độ tùy chọn: Speech-First vùng lời nói, hoặc thêm phân vai Sherpa trước Whisper. Giữ mặc định Chính xác cũ để so sánh.
- VAD quét cửa sổ 60 giây với biên 2 giây, gom khoảng gần nhau thành cụm tối đa 25 giây; giữ nguyên khoảng im lặng và tọa độ sample. Không xuất WAV từng câu.
- Sherpa bổ sung vùng lời nói và điểm cắt ưu tiên ở khoảng nghỉ giữa lượt nói; không tự gán vai vào phụ đề. Có thể giải mã WAV thêm một lần cho Sherpa.
- Bỏ bước chia nhỏ theo từng từ riêng trong hai chế độ mới, vẫn giữ kiểm tra im lặng và căn chỉnh tùy chọn. Phục hồi khoảng trống dùng lại bản đồ vùng nói; giới hạn cũ 16 ứng viên, hai lượt kiểm chứng.
- Checkpoint từng cụm, báo cáo coverage.json và Trung tâm chất lượng. Không khẳng định vùng VAD chưa phủ là câu thực sự bị mất.
- Giữ Gemini Smart Translation/Web Bridge, không thay bố cục chính. Xem reports/RC94_VALIDATION.md.

# RC93 – Smart Translation & Compact Workspace

- Giữ nền tảng khởi động RC92 và nút thu gọn Timeline. Dùng QBoxLayout chuẩn Qt để đặt hai nhóm Phụ đề cạnh nhau khi đủ chỗ, xếp dọc khi hẹp; giới hạn chiều rộng trường nhập.
- Thu gọn ô chế độ âm thanh, giọng đọc, tốc độ và căn khớp; giữ âm lượng gốc vì có đường fallback khi thiếu thuyết minh.
- Gemini: tự động lập lô theo ngân sách, chế độ toàn bộ có kiểm tra trước, phân lô 80 câu; ID toàn cục, checkpoint theo ID, phục hồi câu thiếu và JSON đầu ra bị cắt khi có đối tượng hoàn chỉnh. Không gửi countTokens mỗi lô. Timeout 180 giây, hủy khi chờ quota/backoff, giữ giới hạn quota cục bộ. Không đổi model tự động.
- Gemini Web Bridge: xuất JSON/ASS và prompt vào clipboard, mở web thủ công, nhập JSON/ASS/SRT với kiểm tra định danh/timecode; chỉ thay văn bản, giữ metadata nguồn. Cập nhật trực tiếp bảng phụ đề và chuyển khóa vai hợp lệ theo ID; không dựng lại bảng giọng từng câu.
- Thêm preset Tiên hiệp và Lồng tiếng; thời lượng chỉ dùng làm gợi ý, không lược ý. Không thêm thư viện bắt buộc. Xem `reports/RC93_VALIDATION.md`.

# RC92 – Startup Stability & Native Workspace

- Thay layout CompactFlow tự viết của RC91 bằng QFormLayout/QHBoxLayout Qt chuẩn, giữ bố cục nhỏ gọn, font popup giới hạn và tín hiệu preview.
- Gắn panel thiết lập video vào trang trước khi hiển thị; không tạo cửa sổ tạm không có parent. Giữ nút thu gọn timeline và chỉ lưu trạng thái khi người dùng đổi.
- Khởi động các timer sau khi xây dựng xong MainWindow, bỏ lượt làm mới hai bảng speaker trùng sau refresh_voices.
- Safe Start bỏ qua trạng thái panel, geometry, giao diện màu/wallpaper và độ trong suốt; không tự ghi đè thiết lập đã lưu.
- Log phiên bản, đường dẫn package, thời gian xây dựng từng trang, trạng thái hiển thị MainWindow.
- Kiểm tra model Sherpa trước cả phân vai ban đầu và phân tích lại câu chọn/chưa rõ.
- VERIFY.bat kiểm tra cả MainWindow ở chế độ thường và an toàn; VERIFY_GUI.bat kiểm tra riêng bằng Qt native, sử dụng dữ liệu/thiết lập tạm.
- Không thay đổi model AI, thuật toán ASR/OCR/TTS/dịch hoặc phụ thuộc bắt buộc. Chi tiết: reports/RC92_VALIDATION.md.

# RC91 – Corrected Timeline & Compact Subtitle Workspace

- ZIP RC90 đã gửi trước đây trùng SHA-256 với RC89; RC91 là bản chỉnh sửa thực tế từ mã nguồn đó.
- Thêm nút Dòng thời gian dạng thu gọn/mở rộng, ghi nhớ bằng QSettings, giữ nguyên đối tượng timeline và cập nhật lại khi mở.
- Gộp kiểu chữ, màu và hiệu ứng vào bố cục CompactFlow tự ngắt hàng, giữ chiều rộng tự nhiên của các trường; hai checkbox cơ bản nằm cạnh nhau khi đủ chỗ.
- Ẩn màu karaoke khi tắt và giữ các tín hiệu preview hiện có; bỏ tiêu đề timeline lặp.
- Không thay đổi thuật toán AI hoặc Gemini. Xem `reports/RC91_VALIDATION.md`.

# RC89 – Compact Font & Voice Evidence Cache

- Giới hạn ô font, bảng màu và kích thước popup font; giữ các tín hiệu font và preview gốc.
- Cache LRU trong RAM tối đa 4096 vùng phân loại giọng mặc định giữa các tác vụ, khóa theo PCM SHA-256 và phiên bản engine.
- Xem `reports/RC89_VALIDATION.md`.

# RC88 – Compact Workspace & Unified Processing

- Gọn bố cục âm thanh và phụ đề, giới hạn ô số, ẩn tùy chọn không dùng, tooltip và mẫu màu.
- Mixer Pro chỉ được chọn khi chế độ trộn hoạt động.
- Tái sử dụng kết quả phân loại/VAD cho vùng timecode giống nhau trong cùng tác vụ.
- Xem `reports/RC88_VALIDATION.md`.

# RC87

- Kiểm tra hỗ trợ người nói và VAD cho cả nhãn ONNX trực tiếp.
- Phân loại lại câu chọn/chưa rõ qua quy trình toàn video, chỉ cập nhật dòng yêu cầu, giữ khóa.
- Hiển thị bằng chứng cụm nguồn và nhãn ONNX gốc trong bảng duyệt.
- Đổi định danh checkpoint phân vai batch.

# RC86

- Sherpa kiểm tra một người nói trước khi đề xuất hợp nhất nhiều đoạn ASR; từ chối khi thiếu bằng chứng.
- CTC tiếng Trung tùy chọn căn mốc câu phục hồi trong vùng OCR, không cắt bỏ biên ASR đã biết.
- Hiển thị trạng thái căn mốc và bảo vệ timecode chồng lấn khi áp dụng.

# RC85

- Lưu tối đa 32 vùng OCR theo định danh metadata nguồn; xác nhận lại trước khi dùng.
- Xem mốc và thử OCR ngoài luồng GUI.
- Phục hồi nhóm 2–6 câu ASR thiếu chữ bằng OCR + hai ASR, duyệt thủ công, giữ biên thời gian ASR.
- Đồng bộ tên Portable.

# RC84 – Smart Subtitle Region & Translation Workspace

- Hybrid: quét 16 mốc đại diện bằng FFmpeg/Tesseract, đề xuất vùng chữ ổn định, xác nhận bằng khung kéo/resize và thử OCR mẫu.
- Dịch Gemini: bỏ hàng engine duy nhất, cân đối nút chính, gom cấu hình API và công cụ model/hạn mức/token.
- Không thêm phụ thuộc hoặc đổi thuật toán ASR.

# RC83 – Intelligent Subtitle Recovery

- Phục hồi có duyệt: OCR ổn định + SenseVoice + Paraformer đồng thuận; giới hạn 16 vùng/45 giây mỗi engine.
- Giữ timecode ASR khi bổ sung chữ; câu mới dùng mốc OCR tạm và không chồng lấn.
- Tái sử dụng cache PCM/bằng chứng, giữ báo cáo và lựa chọn thủ công.

# RC82 – Hybrid Subtitle Reconstruction

- Giảm chia vụn trong cùng segment Whisper ở chế độ Chính xác/CTC, giữ dấu kết câu và khoảng nghỉ dài.
- Khôi phục lối truy cập Hybrid ASR/OCR tiếng Trung trong giao diện: chọn ROI, quét Tesseract, ghép khớp nguyên văn, duyệt sửa 1:1 thủ công, báo cáo JSON.
- Giữ timecode ASR, báo vùng OCR thiếu/khác chữ; không tự thêm câu thiếu.
- Cập nhật portable và hướng dẫn.

# RC81 – Coordinated AI Runtime & Speaker Cache

- Cancellable model admission for ASR, speaker, voice classifier, emotion, TTS verification and external music.
- Full-audio Sherpa diarization result cache, SHA-256 audio and all installed speaker weights, count and engine/release identity.
- Retain overlap evidence; validate cache intervals and checksum; soft LRU 64 MiB/64 keys.
- Portable names aligned to RC81.

# RC80 – Unified ASR Cache Workflow

- Cache PCM mono 16 kHz dùng chung Whisper/Sherpa, định danh SHA-256 nguồn và metadata FFmpeg; kiểm tra checksum PCM, không lưu bản AAC phục hồi.
- Cache bằng chứng độc lập theo từng model đối chứng, tiếp tục kiểm tra model sẵn sàng và áp dụng quy tắc đồng thuận cũ.
- Giới hạn cache PCM mục tiêu 256 MiB / 16 file, mỗi WAV tối đa 128 MiB; cache đối chứng 32 MiB / 64 khóa.
- Cập nhật tooltip, tiến trình cache PCM và tên portable/verify RC80.

# RC79 – Smart ASR Cache & Runtime

- Checkpoint schema 2 với SHA-256 nội dung; bỏ qua cache hỏng.
- Dọn cache ASR cũ theo thời điểm truy cập, mục tiêu 512 MiB/128 phiên; bảo vệ phiên hiện tại.
- Sherpa ASR và VAD chỉ nạp khi khối chưa có cache.
- Đồng bộ tên phiên bản portable.

# RC78 – Lazy Media & Resource Coordination

- Lazy audio dock and Live Mixer slave players.
- External music inference holds model lock and releases loaded TTS; retains memory thresholds.
- Account gap recovery budget for actual decode passes.
- Portable candidate name RC78.

# RC77 – Startup Lifecycle & Bounded ASR

- Manual video recovery, lifecycle diagnostics, auxiliary dialogs excluded from quit-on-close.
- Safe start honors environment flag. Gap recovery limited to 8/16 candidates; skip second pass for invalid first hypothesis; versioned gap cache.

# RC76 – Startup Reliability

- Console-free launcher reports nonzero exit codes, native fault logs, Qt messages and startup stages.
- Optional safe startup skips saved geometry, splitter state, last page and session recovery.
- Existing AI engines unchanged.

# RC75 – Speech Performance & Acceptance

- Benchmark CER/WER/DER/RTF theo clip đầy đủ; so sánh trên cùng tập dữ liệu.
- Cache RAM tối đa 16 hồ sơ embedding, bảo vệ bằng chữ ký nguồn và SHA-256 model.
- Giữ các chức năng RC71–74; xem báo cáo nghiệm thu và tồn đọng.

# RC74 – Character Memory & Smart Review

- Lưu hồ sơ embedding từ câu đã khóa, tối đa 6 mẫu mỗi nhân vật.
- Đối chứng hồ sơ theo model SHA-256, ngưỡng tương đồng và khoảng cách ứng viên.
- Thêm nút lưu, đối chứng và duyệt vai trong cửa sổ nhân vật.
- Chỉ đề xuất, không tự đổi nhãn.

# RC73 – Unified Speech & Speaker Alignment

- Thêm tác vụ tách câu nguyên ngữ theo timestamp từng từ và vùng người nói Sherpa.
- Duyệt từng đề xuất, không tự động gán danh tính từ lần phân vai mới.
- Bảo vệ câu đã gán vai, câu khóa, văn bản gốc và vùng thời gian không chồng lấn.
- Giữ CTC và các chức năng RC72; chưa tích hợp tách câu tự động vào batch/API.

# RC72 – Precision Speaker Intelligence

- Phân vai toàn video trước khi phân nhóm chất giọng Nam/Nữ.
- Đồng nhất bộ phân loại ONNX của GUI và batch; hồ sơ nhiều câu, từ chối bằng chứng mâu thuẫn.
- Đối chứng embedding thứ hai tùy chọn; không tự tải model.
- Đổi khóa checkpoint batch phân vai.

# RC71 – Precision Speech Consensus

- Opt-in Mandarin consensus with SenseVoice and Paraformer; audit original text, bounded retries, preserve segment timing.
- Existing OCR fusion, glossary, gap recovery and CTC retained.

# RC70 – Voice & Emotion Dialog Redesign

- Thiết kế lại cửa sổ **Nhân vật và giọng nói** theo 3 khối rõ ràng: bảng nhân vật & giọng, thao tác gán giọng, đồng bộ & thư viện giọng.
- Thiết kế lại cửa sổ **Cảm xúc lời thoại** theo 3 khối: điều khiển cảm xúc, thư viện cảm xúc, phân tích & báo cáo.
- Tăng kích thước tối thiểu của hai cửa sổ để hiển thị nội dung thoáng hơn và giảm chồng chéo.
- Giữ nguyên logic xử lý phân vai, quản lý mẫu cảm xúc và phân tích cảm xúc; chỉ thay đổi bố cục giao diện.

## RC100 – Professional Editing Workspace
- Restore RC94-inspired dialogue-first layout with RC99 functions; add Preview focus and layout reset. See reports/RC100_VALIDATION.md.

## RC105 – Audio below editor
- Explicit editor ownership: timeline, status and export; audio disclosure and body follow editor.

## RC108 – Advanced Speech & Production Integration
- Short-clip gap verification, batch ASR glossary and recovery options, editor subtitle style snapshot, shared casting allocator, navigation regression update. See reports/RC108_VALIDATION.md.

## RC110 – Emotional Production & Casting Review

- Integrate optional emotion bank and source dynamics in Editor production.
- Track bank and reference audio signatures; add casting statistics and original dialogue audition.
- Localize emotion bank labels. See reports/RC110_VALIDATION.md.

## RC111 – Precision Caption Production
- Shared caption layout policy for editor and batch, source text preserved; bounded preview formatting cache and redundant playhead repaint reduction. See reports/RC111_VALIDATION.md.

## RC119 – Group Timeline Drag
- Drag selected subtitle blocks as a group; snap, bounds, atomic validation and undo.
- Preserve RC118 source button layout.
- See reports/RC119_VALIDATION.md for limitations.

## RC120 – Noise-aware ASR
- Optional speech-band and light FFT noise reduction, dual VAD evidence, original PCM alignment, batch options. See reports/RC120_VALIDATION.md.

## RC121 – Recall-first adaptive ASR
- Automatic dual-source gap audit, including outside VAD, conservative agreement, uncertainty report. See reports/RC121_VALIDATION.md.

## RC122 – Adaptive Acoustic Recovery
- Conditional third acoustic view in recall_auto; preserve unresolved alternatives and empty-window counts.
- Forward ASR glossary into coverage decoding; clamp reads to PCM length.
- See reports/RC122_VALIDATION.md for scope and limitations.

## RC124 – Deep Recall Review

- Audit empty Whisper windows with independent recognizer; retain independent-only hypotheses for review without inventing timestamps.

## RC125 – Acoustic Recall Alignment
- Optional local CTC recovery of independent-only Chinese dialogue candidates; preserve existing cues and report unresolved candidates.

## RC146 – Unified Recognition Intelligence
- Shared optional verification reservations for Sherpa and selective CTC recovery/alignment; preserve deferred evidence.
- Task-local exact CTC reuse and completion telemetry.
- 168 selected regression tests passed; see reports/RC146_VALIDATION.md for scope and limitations.

## RC164 – Semantic Narration / Selective Production

- Semantic boundary-aware narration and opt-in Vietnamese measurement pronunciation.
- Chapter range selection, separate output manifests, shared valid chunk checkpoints and project locks.
- See docs/RC164_UNIFIED_PRODUCTION_NARRATION_VI.md and reports/RC164_VALIDATION.md.

## RC165 – Audiobook Workspace
- Chapter inspector, selective chunk regeneration and regression coverage.
- See docs/RC165_AUDIOBOOK_WORKSPACE_VI.md for scope and limitations.

## RC183
- Consolidate exact CTC evidence cache across recall and omission recovery; reject malformed bounds. 66 selected tests passed. See docs/RC183_WORKFLOW_CONSOLIDATION_VI.md.

## RC196 – Professional Audio Studio
- Bounded mixer progress reads, truncated WAV rejection, source signature guard before output publication, compact Studio labels. 116 selected tests passed. See docs/RC196_AUDIO_STUDIO_VI.md.

## RC200 – Production Candidate
- Shared source/frozen worker entry for dubbing and audiobook; windowed launcher routes worker before GUI imports. Windows EXE validation pending. See docs/RC200_PRODUCTION_CANDIDATE_VI.md and reports/RC200_VALIDATION.md.

## RC202
- Tách câu theo người nói: lọc ứng viên trước ASR, checkpoint tùy chọn, phạm vi chọn, báo cáo lý do, đối chiếu dấu câu bảo thủ. 106 test đạt, 2 bỏ qua (hồi quy chọn lọc).

## RC205
- Multi-cue content review with shared PCM/model and lazy model acquisition on checkpoint misses.
- Preserve original timing, protected cues and linked translations.
- Targeted regression: 52 passed; full suite and Windows/model acceptance pending.

## RC206 – Adaptive Dialogue
- Separate speaker evidence states; bounded exact word search, guarded short Han dialogue and interword overlap handling. 89 selected tests passed, 1 skipped.

## RC207 – Unified Speaker & Voice Director
- Integrate voice assignment into the recognition speaker section; consolidate retry scopes, collapse advanced tools, retire emotion/prosody GUI and production options including legacy worker requests. Preserve shared ASR utilities and old data. 222 selected tests passed, 1 skipped; Windows GUI and model acceptance pending. See docs/RC207_UNIFIED_SPEAKER_VOICE_VI.md.

## RC208 – Contextual Speaker & Acoustic Intelligence
- Relocate selected-cue TTS regeneration to cue inspector and timeline context menu.
- Share safe context bounds across speaker candidate screening and regional recognition; preserve final word-level checks.
- Targeted regression: 105 passed, 1 skipped. See docs/RC208_CONTEXTUAL_SPEAKER_VI.md.

## 18.0.6rc209 – Unified Subtitle Workspace
- Unified review/report entry, timing commands and manual shift scope selector; removed unused export widget.
- Shared lazy regional model for word and cue evidence; unchanged inference policies and checkpoint keys.
- Targeted regression: 70 passed. Windows GUI and real model inference not verified. See docs/RC209_UNIFIED_SUBTITLE_WORKSPACE_VI.md.

## RC210 – Unified System Control & Stability
- Central model and environment controls, compact resource display, scrollable task pages, safe memory policy retained. See docs/RC210_SYSTEM_CONTROL_VI.md and reports/RC210_* for test evidence and limitations.

## 18.0.6rc211 – Adaptive Visual & Status Intelligence
- Collapsible model center, semantic task status colors, three static surface finishes.
- Preserve RAM protection and existing task algorithms; automatic recovery remains pending.
- Selected regression: 271 passed. Windows GUI validation pending.

## RC212 – Smart Caption Placement & Motion
- Added normalized safe-area caption anchors with explicit scope and motion headroom.
- Added shared bounded multi-stage scale/opacity effects for Qt preview and ASS, plus sweep karaoke option.
- Selected regression: 125 passed (including real FFmpeg/libass frame test). Windows GUI and real-world performance not validated. RAM recovery/model-manager backlog retained.

# RC213 – Advanced Caption Effects & Responsive UI

- Add independent caption surfaces Neon Glow, 3D Depth, Cinema Halo and Ink Contrast, with accent color, ASS and approximate Qt preview support.
- Reserve surface padding for anchors and wrapping; flexible effect form fields.
- Preserve one ASS dialogue per cue; 106 selected tests passed including real libass render. Windows/Qt and full suite pending.

## RC214 – Intelligent Recognition & Speaker Optimization
- Reuse speaker interval index; assess only matched candidate words; preserve scoring and caption content.
- Selected regression: 199 passed, 1 skipped.

## RC215 – Unified TTS & Audio Production
- Reuse validated base clips within a task, guard borrowed checkpoint metadata before publication, support cancellation during PCM validation. 193 selected tests passed. See docs/RC215_TTS_AUDIO_VI.md.

## RC216
- Shared cache eviction guard and mixer tooltips. See docs/RC216_CACHE_SAFETY_VI.md.

## RC217 – Unified Model Manager
- Bảng Whisper, tooltip, tổng dung lượng logic và quét chịu lỗi; 117 kiểm thử chọn lọc đạt. Xem docs/RC217_MODEL_MANAGER_VI.md.

## RC218 – Caption Position Keyframes
- Rise Reveal, Side Glide: nội suy vị trí Preview/ASS; bảo toàn vị trí đích khi nhập lại.
- Sửa alpha bóng chữ trong chuyển động. 108 kiểm thử đạt; xem docs/RC218_CAPTION_POSITION_KEYFRAMES_VI.md.

## RC219 — Production Stability & Performance

- Bảo vệ vòng đời khóa dự án, phục hồi manifest audiobook sai kiểu, kiểm tra phiên bản package khi nghiệm thu.
- Đồng bộ Portable RC219; 181 kiểm thử chọn lọc đạt. Toàn suite chưa hoàn tất; xem báo cáo.

# RC220 – Adaptive RAM & Automatic Recovery

- Bounded opt-in isolated dubbing replay on typed memory pause; GUI normal dubbing enables it. Stable RAM gate, cancellation, no regeneration replay. 107 focused tests passed; Windows/native-model validation pending.

# RC221 – Unified Cache & Storage Director

- Add explicit aggregate soft quota and background inventory for disposable PCM, ASR evidence and Sherpa refinement caches. Skip busy writer stripes, changed files and links; retain checkpoints. 54 selected tests passed. Windows/native model/full suite pending.

## RC250 – Adaptive Speaker Identity
- Bounded acoustic embedding verification for contextual binary voice assignments; see reports/rc250_release.md.

## RC251 – Speaker-First Context Recovery
- Bounded acoustic recovery within a single uncontested speaker turn; shared context windows; integrated binary GUI and autonomous path. See reports/rc251_release.md.

## RC257 – Persistent Video Workspace & Production Speaker Controls
- Save independent panel sizes; reset clears saved layout sizes.
- Batch and automatic production now carry speaker count, classifier variant and experimental cluster correction settings.
- 108 targeted tests passed; Windows and real AI validation pending.

## RC267 – Adaptive AI Execution Director
- ASR and dubbing stage telemetry in Performance Center; preserve separate execution totals and deterministic audio results. See reports/rc267_release.md.

## RC294 – Deep Performance & Production Hardening
- Exact embedding session LRU and stronger ASR checkpoint model identity; see reports/rc294_release.md.

## RC295 – Intelligent Offline Story Director
- Fix synchronous long-story analysis and excessive table rendering; add worker execution, cancellation, paging and review filters.
- Conservative contextual speaker attribution with explicit tags, action/pronoun suggestions, aliases and exact confirmed-span preservation.
- See reports/rc295_release.md for verification and limits.

## RC296 – Deep Narrative Intelligence
- Bounded compound speech and internal-thought attribution; targeted screenshot regression.
- See reports/rc296_release.md for verification and remaining scope.

## RC300 – Hybrid Narrative Intelligence
- Optional local semantic review with bounded context and candidate IDs, literal evidence validation, budget, cancellation and fail-soft behavior.
- No new dependencies; existing rule analysis remains default.

## RC301 – Adaptive Semantic Reasoning
- Optional semantic batching and local model discovery; see reports/rc301_release.md.

## RC302 – Narrative Structure Intelligence
- Paragraph-local quote recovery and six structural display categories.
- Word role import with exact source alignment and conflict flags.
- Real-document benchmark and limitations: reports/rc302_release.md.

## RC303 – Local AI Readiness Fix
- Handle local AI connection failures without fatal task errors; model discovery and preflight checks; compact two-row controls. See reports/rc303_release.md.

## RC307 – Media Source Integrity Fix
- Reject incomplete media consistently in audio audit and ASR; actionable Vietnamese diagnostics.
- Preserve existing output on error; 24 media and 112 story regression tests passed.

## RC308 – Global Narrative Evidence
- Added document-wide identity index and bounded extra attribution for complex speech tags and thoughts; 57 additional proposals on supplied story corpus.
- Preserve RC307 media integrity, hidden local AI, original source spans and audiobook fallback. See reports/rc308_release.md for limits and tests.

## RC309 – Scene Evidence & System Reply
- Bounded offline scene-state, vocal reaction and explicit system-recipient reply evidence; see reports/rc309_release.md.

## RC310 – Unified Narrative Evidence Audit
- Independent clause evidence audit, document identity index, conflict protection; see reports/rc310_release.md.

## RC312 – Deep Recognition Intelligence
- Harden native OCR single-image I/O and exact blank-frame scheduling; reuse ASR evidence fingerprint and skip empty consensus; strengthen speaker model metadata checks. See reports/rc312_release.md for limitations and tests.

## RC313 – High Performance Voice Studio
- Optimize exact acoustic sample pair search and signal-only WAV validation; strengthen voice library and reference refresh signatures. See reports/rc313_release.md for scope and limitations.

## RC314 – Professional Video Workspace (timeline geometry and waveform)
- Reuse viewport waveform geometry, limit playhead repaint regions, index row lookup, and reuse NumPy PCM peak buffers. See reports/rc314_release.md for verification and scope limitations.

## RC329 – Voice Retry Integrity
- Check reference and model identity around TTS transcript retries and before replacement; honor cancellation.
- Selected regression: 119 passed. See reports/rc329_release.md.

## RC383 – Narrative Actor Switch Guard
- Prevent incorrect inherited speaker labels after explicit unnamed actor changes.
- 190 selected tests passed; see reports/rc383_release.md.

## RC402
- Added bounded semantic role analysis and conflict protection; see reports/RC402_SEMANTIC_ROLES.md. Corpus coverage unchanged.

## 18.0.6rc403
- Experimental turn-local interaction graph and explicit question/reply candidate inference; default disabled pending corpus gains. See reports/RC403_INTERACTION_GRAPH.md.

## 18.0.6rc406
- Add experimental bounded dialogue sequence evidence and observer API; preserve default attribution. See reports/RC406_SEQUENCE_REASONING.md.

## RC410 – Dynamic Character Identity
- Experimental direct unnamed-speaker evidence and isolated source-offset identities; default off. See reports/RC410_DYNAMIC_IDENTITY.md.

## RC411 – Semantic Event Intelligence
- Added bounded event-chain analysis with explicit actor transitions, fronted observation clauses, apposition, target separation, and modality checks. Shared fallback in `before_roles`; only unknown rows receive new assignments via existing conflict-aware clause enrichment.
- Five additional named proposals across three supplied sources; no prior labels or spans changed. See `reports/RC411_SEMANTIC_EVENTS.md`.

## RC421
- Scoped directed kinship/address evidence with ambiguity, scene and expiry guards. See reports/RC421_CONTEXTUAL_ADDRESS.md.

## RC433
- Retire legacy video diarization routes and model downloader options; preserve Sherpa ONNX.

## RC439
- Preserve failed-probe JUnit evidence, report shard coverage and include project root in acceptance imports. See reports/RC439_ACCEPTANCE_EVIDENCE.md.

## RC457 – Shared Narrative Context
- Shared parse-local clause, boundary and direct speech evidence for perspective and continuity.
- Conservative pronoun switch guard. See reports/RC457_SHARED_NARRATIVE_CONTEXT.md for validation and limitations.

## 18.0.6rc458
- Extend retrospective speech completion and same-subject action-chain evidence; reject non-identity grammatical prefixes. See reports/RC458_SEMANTIC_RECONSTRUCTION.md.

## RC461 – Narrative Subject & Discourse Intelligence
- Suspended speaker hypothesis and guarded one-sided discourse continuation; 611 RC4xx tests pass. No corpus coverage gain. See reports/RC461_DISCOURSE.md.

## RC462 – Explicit Body-Subject & Speech Evidence
- Recognize bounded body-state ownership and explicit speech; eight new suggestions, one earlier attribution flagged conflict. 624 selected RC4xx tests passed. See reports/RC462_BODY_SUBJECT.md.

### RC466 – Managed AI installation (experimental package refresh)
- Added pinned SHA-256 checked CPU llama.cpp and Qwen3.5-4B GGUF downloader, resumable partial files, inference smoke test and managed scene review lifecycle.
- Added INSTALL_AI.bat, VERIFY_AI.bat, START_AI.bat; managed review auto-stops only its own subprocess. No default AI enablement or quality certification.
- See reports/RC466_MANAGED_AI.md for test evidence and limitations.

## RC466 – Resumable Managed AI (experimental)
- Persist each scene AI phase in a project-specific SQLite checkpoint; resume after interruption or budget exhaustion and revalidate cached evidence.
- Track total groups and actual new/cached requests; preserve manual anchors.
- See reports/RC466_AI_CHECKPOINT.md for tests and limitations.

## RC469 — Compact AI Review Workspace
- Simplified experimental story AI panel; presets, advanced disclosure, second-pass progress and clearer managed summary. See reports/RC469_AI_WORKSPACE.md.

## RC470 — Experimental Subtitle Context Review
- Added opt-in SRT text review CLI using the existing managed Qwen runtime; bounded selective batches, exact quote validation, report only, no source changes. No acoustic recall claims or GUI integration.

## RC482

- Experimental read-only speaker acoustic confirmation with manually verified identity anchors; see reports/RC482_ACOUSTIC_FUSION.md.

## RC483
- GUI experimental acoustic identity review, manual reference selection and source-bound worker. See reports/RC483_ACOUSTIC_WORKSPACE.md.

## RC484
- Source-bound confirmed speaker reference profiles, exact cue matching even after renumbering, optional persistence and explicit deletion. See reports/RC484_SPEAKER_PROFILES.md.

## RC485
- Selected acoustic identity review for known/unknown roles; manual approval, stale/locked/TTS-bound guards, editor undo integration. Experimental.

## RC486
- Budgeted automatic acoustic candidate selection, prioritizes current warnings and balances labels; opt-in GUI, manual approval. See reports/RC486_AUTO_SPEAKER.md.

## RC487
- Experimental speaker reference suggestions and per-profile consistency diagnostics; manual confirmation remains required. See reports/RC487_PROFILE_QUALITY.md.

## RC669
- Preserve zero-duration ASR word tokens and improve invalid-word diagnostics.
- Guard speaker Qt callbacks during teardown.
- Bounded post-transaction coverage revalidation and optional extra collection.

## RC702 – Persistent Recovery Intelligence
- Persist fully completed empty recovery windows across sessions; resume prioritizes remaining windows. See reports/RC702_PERSISTENT_RECOVERY.md.

## RC703 – Adaptive Resource Intelligence
- Bounded short-edge reservation, residual-safe budget clipping, target-budget status. See reports/RC703_ADAPTIVE_RESOURCE.md.

## RC709 – System Stabilization
- Invalidate unreadable stage outputs and all changed ancestor branches.
- Update obsolete RC102 layout regression assertion to match adaptive form layout.
- Expanded regression: 136 passed; full acceptance pending.

## RC730 – Contextual Reasoning
- Revoke solitude-based speaker inheritance on an explicit named vocative or a confirmed unknown speaker; preserve ordinary third-person mentions and original text.
- Six new regression cases; 607 selected tests passed.

## RC731 – Adaptive Voice Intelligence
- Adaptive narration recognizes the start of whitespace at the exact character cap, avoiding unnecessary fragments and extra TTS inputs.
- Tail planning accounts for stripped separators; preserves protected expressions and existing paragraph preference.
- Adaptive policy v4 invalidates incompatible audiobook plans; legacy non-adaptive policy is unchanged.

## RC735 – Production Benchmark
- Optional strict recognition A/B evidence gate, arithmetic validation and review thresholds; 214 selected regression tests passed. No real-model release certification.

## RC776 – Smart Visual Composition
- Add generic portrait horizontal-caption safe placement and regression tests.

## RC779 – Portrait Preview Repair
- Repair compact composer controls and expose export layout in Preview.
- Add interactive selected-caption placement in portrait layout with safe-area projection and existing committed edit.
- 56 targeted regression tests passed; Windows Qt acceptance pending.

## RC784 – Advanced Visual Editing
- Layout dialog caption resize handle, shared font-size control and overflow warning.
- Unified validation for position and size changes.
- 82 targeted tests passed; Windows Qt acceptance pending.

## RC785 – Unified Visual Interaction
- Main Preview resize handle, global Inspector font commit and stale-state guard. 61 targeted tests passed; Qt/Windows interaction not verified.

## RC789 – Unified Compression Intelligence
- Cumulative quality gate against original codec and cadence; conservative fallback and diagnostic report. See reports/RC789_UNIFIED_COMPRESSION.md for scope and limitations.

## RC790 – Shared Compression Engine
- Reuse exact normalized FFV1 samples across compression stages within a job, bounded to 256 MiB.
- Preserve quality gates; 33 distinct selected tests passed.

## RC794 – Persistent Media Processing
- Reuse verified encoded visual segments across full exports; bounded local cache and SHA-256 verification.

## RC833 – Precision Recognition Quality Gate
- Add source-bound, read-only timecode preflight to manual TTS workflows; warn on gaps, overlaps and missing/stale audit; reject invalid timecodes before confirmation.
- Probe selected source duration before confirmation and reuse it. No model changes. Selected regression: 64 passed.

## RC888 – Intelligent Preview Modernization
- Redesign Long Video Composer preview with quick mode tabs (Nguồn / Audio / Mẫu), compact transport controls and a reload action.
- Preview launch button now adapts to the selected source, and source/audio preview auto-selects the first available item for faster inspection.
- This release keeps the RC887 recovery budget logic intact while preparing the workspace for broader RC888 production UX consolidation.

## RC891 – PA4 Unified Composer Studio
- Reworked the Long Video workspace around the approved PA4 concept: a clearer subtitle, readiness chip, compact multifunction preview transport and a 3-step export workflow.
- Added quick export profile chips (Cân bằng / Chất lượng / Dung lượng / Tùy chỉnh) that stay synchronized with the existing profile selector.
- Added ±10s preview seek controls and grouped export actions into Kiểm tra nguồn → Thử 20 giây → Xuất MP4 for a smarter, more guided workflow.

## RC895 – Shared Acoustic Evidence Director
- Task-local bounded exact-interval spectral evidence shared by primary, raw and independent ranking; no retained PCM or change to admission or decode budgets.
- Report profile hits, scans and PCM bytes avoided. Composer fullscreen reuses the current video surface, with Escape/close restoration.
- 265 selected tests passed; Windows Qt, real-model quality and RAM benchmarks pending.

## RC896 – Intelligent Recognition Arbitration
- Validate segment and word intervals before classifying content or timing conflicts; reject nonfinite, negative, overlapping, boolean or out-of-segment evidence.
- Same-text isolated ASR retries with sufficient confidence can route to existing timing review; weak same-text evidence remains uncertain rather than silently verified.
- Preserve original rows and inference limits. 214 selected tests passed; no Windows/model benchmark.

## RC897 – Recovery Stage Outcome
- Propagate bounded recovery stop reasons and confirmed attempt coverage to the completion pipeline.
- Preserve pending recovery across checkpoint saves without repeating the same stage within a session; retain timing/content work.
- 171 selected regression tests passed (7 new). Real model and Windows Qt acceptance pending.

## RC898 – Review-aware recovery admission
- Confirm completed recovery windows only after review; unselected or uncommitted proposals keep their target windows eligible for future sessions.
- Preserve session-local dispatch exclusions and existing inference budgets. No additional models or decoding calls.
- Seven new tests; 177 selected tests passed. Existing legacy checkpoints are not retroactively corrected. Windows Qt and real-model benchmarks pending.

## RC899 – Short Residual Cached Evidence
- Allow valid raw context cache evidence to project into 100–199 ms partial residuals without granting fresh inference. Preserve existing 200 ms fresh retry threshold and silence/word validation.
- Measure raw cached coverage gain at 1 ms precision; report short cache hits and actual coverage gain separately.
- Three new regression tests, 144 selected tests passed on Linux. No real-model or Windows acceptance.

## RC900 – Strategy Outcome Intelligence
- Aggregate coverage, new decode calls and zero-gain groups by acoustic route and cached/raw evidence; recheck minimum fresh retry length after cached projections.
- Surface strategy summaries in recovery review. 300 selected tests passed; real-model and Windows validation pending.

## RC901 – Adaptive Strategy Memory
- Task-local paired raw retry observations by primary acoustic route; advisory reordering only under competing budgets and a 50 percentage-point observed proposal-coverage advantage. Unknown routes preserve baseline ordering. No cross-job learning or speech-confidence claim.
- Preserve affordability, cancellation, cache gates and raw retry limits. Report actual reordered candidates in review.
- Selected regression: 246 passed, including two new tests. Windows Qt and real ASR benchmarks pending.

## RC902 – Persistent Verified Strategy Intelligence
- Persist only positive Deep raw-retry group outcomes after all exact proposals were selected and are present in the committed subtitle table. Mixed review and empty/rejected results do not train the persistent history.
- Reuse bounded history in the same PCM/model/settings ASR checkpoint; validate checksum, scope, record types and unique identifiers. Include the file in existing cache eviction.
- Seed the RC901 advisory strategy order without increasing budget or treating proposal coverage as speech truth. 260 selected tests passed; real-model and Windows Qt validation pending.

## RC903 – Minimal Composer Transport
- Compact flat composer buttons; single playback row and popup for secondary monitor/frame settings; native play/pause, stop and fullscreen icons. Explicit exclusive mode group; retain independent monitor and export settings.
- Count each exact strategy observation once per task, including reviewed history, without changing inference budgets.
- 271 selected tests passed. Qt/Windows visual acceptance and real model benchmarks pending; unified ASR/VAD/CTC orchestration and PA4 timeline/waveform not implemented here.

## RC904 – Compact Source and Settings Design
- Move source add/delete/reorder actions into compact header controls; disable delete without selection and reorder without a single selected current item or at list boundaries.
- Consolidate profile save/load and cache maintenance into a single menu. Remove overview outline and use a compact reset-layout icon.
- Keep existing export, recovery and preview engines unchanged. Windows Qt/DPI acceptance pending.

## RC905 – Source Timeline Intelligence
- Compact two-track source timeline from verified inspection metadata, click to open source from start, playback position marker for unique paths.
- Invalidate timeline on composition revision changes; no extra probes or decoders. Not an editable output timeline; no thumbnails or waveform.
- 254 selected tests passed, including 11 new tests. Qt/Windows visual acceptance and real AI benchmarks pending.

## RC906 – Smart Media Visualization
- Opt-in bounded cached source thumbnails and full-chapter waveform for eligible sources; revision and snapshot guards.
- Selected tests: 209 passed; synthetic FFmpeg smoke test passed. Windows Qt acceptance pending.

## RC907 – Unified Workspace Design
- Composer buttons share active theme palette; compact equal preset controls and top settings menu.
- Video & Dubbing: Audio disclosure precedes Export file disclosure.
- Source timeline click resolves local source time, defers seek until the player is seekable and clears pending seeks on source invalidation.
- Selected regression: 191 passed. Windows Qt visual acceptance pending.

## RC908 – Adaptive Timeline Viewport
- Pointer-anchored zoom (1–64×), wheel pan, fit-all and optional playhead follow through Preview > Timeline.
- Use the same viewport for painting and source seek mapping. Clip rendering and visit only intersecting source blocks.
- 193 selected tests passed (8 new). Windows Qt interaction and real-model benchmarks remain pending.

## RC909 – Adaptive Media Processing
- Opt-in viewport-local detail extraction for long audio and visible video sources; 120s per audio source, 600s per request, eight unique sources per track, 512 peak bins.
- Reuse existing bounded decoder/cache and render detail at its actual source offset. Keep overview separate; uncovered ranges are not filled with invented detail.
- 39 selected tests passed; wider regression timed out, Windows Qt and real-model benchmarks not verified.

## RC910 – Multi-region Timeline Detail
- Accumulate up to 64 exact media ranges per source snapshot; skip duplicate decoding requests and preserve earlier regions.
- Selected regression: 93 passed; Windows Qt acceptance pending.

## RC911 – Incremental waveform detail
- Subtract the union of existing waveform ranges before requesting further detail. Keep exact thumbnail reuse, existing source snapshot checks and per-source/audio-duration budgets.
- Limit fragmented audio work to eight decode requests per action; prefer larger uncovered gaps within each planned source. Deferred gaps remain eligible on later requests.
- 97 selected tests passed; real FFmpeg synthetic WAV test reused two seconds of overlap and decoded only four of six requested seconds. No Windows Qt or real ASR benchmark.

## RC922 – Adaptive Context Budget Intelligence
- Budget-denied singleton rescue using exact-zero outer PCM padding only.
- Native timing and exact context keys preserved; targeted tests and regression report included.

## RC923 – Intelligent Context Evidence Reuse
- Bounded pointer to validated successful shortened singleton context, reused independently of current decode budget; preserve exact standard cache priority and native timecodes.
- Reject missing, malformed, incomplete or nonzero-trim evidence; retain ordinary recovery path. Include pointer in cache eviction.
- 372 selected regression tests passed; corrected legacy RC99 test signature without changing export logic. Real-model and Windows acceptance pending.

## RC924 – Unified Acoustic Evidence Intelligence
- Bounded multi-context replay and complete singleton raw/trimmed evidence reuse under changed grouping. 376 selected regression tests passed. See docs/RC924_UNIFIED_ACOUSTIC_EVIDENCE_VI.md.

## RC931 – Recognition Pipeline Consolidation
- Chia sẻ chứng cứ phần đệm PCM giữa kiểm tra ngân sách, lập lịch và thực thi; cache LRU theo phiên, 394 kiểm thử chọn lọc đạt.

## RC950 – Conflict Review Workspace
- Reviewed alternatives for pending recovery cues; preserve original timecodes and final insertion review.
- Fix residual report shadowing the subtitle snapshot.
- Selected regression: 467 passed.

## RC983 – Speaker Review Queue
- Xếp hạng theo số mẫu đối chứng độc lập; chọn hàng loạt ≥2 mẫu; cache clip nghe theo snapshot. 93 kiểm thử chọn lọc đạt.

## RC994 – Memory-Efficient Acoustic Recovery
- Reuse private AC buffers and apply local quiet gain without full-run envelope/product allocations; preserve float32 output.
- 68 selected regression tests passed; see reports/rc994*.log.

## RC997 – Model Failure Isolation
- Preserve untouched warm Whisper/RapidOCR leases on failed or cancelled tasks; retain cleanup after actual model activity.
- Regression: 106 passed; see reports/rc997_regression.log.

## RC999 – Composite Model Lease
- Track actual nested Whisper/RapidOCR acquisitions at outer task completion and failure.
- Preserve cache-only Sherpa behavior; 112 selected regression tests passed.

## RC1066 Revision L (development checkpoint)
- Stop unsupported speech-tag propagation; author-cued continuation; recheck unconfirmed subject tags. 424 regression tests passed. Coverage regression disclosed in docs/RC1066_REVISION_L_AUTHOR_CONTINUITY.md.

## RC1066 Narrative Understanding Engine 2.0 — candidate
- New integrated AI-first scene ownership route, open-world grounded identity proposals, blind two-pass review of all unconfirmed speech/thought including prior automatic direct labels.
- Preserve source/manual assignments and offline fallback; separate cache/report, adaptive overflow and inherited CPU memory profile.
- Compare legacy/new on real corpus planning; no actual model inference available in test environment. 512 targeted tests passed. See docs/RC1066_NARRATIVE_ENGINE2.md.

## RC1066 Engine 2.2 – chronological semantic history (candidate)
- Reuse source-bound SQLite hypotheses in reader-only context; deterministic checkpoint replay, duplicate citation removal.
- Surface two admissible but conflicting AI decisions as pending; preserve prior role in diagnostics.
- Add history ablation to real-Qwen benchmark; 531 targeted tests passed. No real inference or demonstrated attribution gain.

## RC1067 – Dual Narrative & Subtitle Context Candidate (Engine 2.9)
- Narrative: source-grounded retrospective speech cues, boundary-local author context, exact excerpt offsets, exact selected targets, budget-prioritized pending groups with chronological ordering within the priority tranche.
- ASR: context-first short VAD gap recovery (120–<600ms), bounded shared PCM contexts, native word projection and two-setting agreement, residual review, conservative word evidence validation.
- A/B on original story: +4 suggested named speakers, no existing role changes; reference matches unchanged. 40-call 8K priority planning: 112 → 211 unresolved/provisional targets.
- Actual video PCM + scripted ASR replay: 0/5 → 5/5 masked short cues, no overlap or original cue edits. Decoder audio duration increased; no actual ASR or Qwen inference.
- 21 focused unittest checks; Python compileall passed. Full pytest, Windows GUI, model accuracy/performance and Portable Offline acceptance pending. See docs/RC1067_DUAL_NARRATIVE_SUBTITLE_VI.md.

## RC1068 – Dual Evidence Candidate (Narrative Engine 2.10)
- Source utterance frames with explicit grammatical subjects and object vetoes; separate anchored system notifications. Actual original-story A/B: 19 new named suggestions, 16 newly classified system notifications, 35 fewer unknowns; no existing speaker changes. Reference 19/26 and 56/89 (not held-out).
- Native insertion anchors: permit 200 ms intra-cue VAD gaps, require unique lexical alignment and concordant native inserted-word times in original holes before CTC; protect final cue and avoid unnecessary CTC.
- Controlled PCM replay: 3/8 to 8/8 correct admission decisions, 5 to 2 scripted CTC calls, 12 to 14 scripted Whisper calls; no real-model inference.
- 37 focused unittest checks. Full pytest, real models, Windows GUI and portable acceptance pending. See docs/RC1068_DUAL_EVIDENCE_VI.md.

## RC1069 — Source Exchange & Omission Budget (Narrative Engine 2.11)
- Bounded source exchange graph: directed replies, interruption question/answer chains, action execution, spoken/private contrast and literal response continuations. 17 new character suggestions on original story, 1,593 unknown remain; 57/89 reference matches (not held-out), no existing voice changed.
- One-view native insertion preflight skips a second decode that cannot meet the existing two-view policy. Keep single-view candidates review-only, avoid CTC, retain actual budget for later regions. Active in application selective workflow; direct API default remains backward compatible.
- Scripted PCM replay: 8/8 admission decisions retained, actual scripted ASR calls 14→10; fixed three-call scenario correct insertions 0→1. No real-model inference.
- 55 focused unittest checks. Full pytest, real model accuracy/runtime, Windows GUI and portable acceptance pending. See docs/RC1069_EXCHANGE_BUDGET_VI.md.

## RC4 – Qt log hygiene and optional runtime diagnostics

- Corrected Qt message-level mapping: Qt informational messages are no longer mislabeled as warnings; genuine Qt warnings/errors remain visible.
- Demoted only the known Qt 6.12.1 Windows precise-timer downgrade notice to DEBUG. Qt's coarse-timer fallback behavior is unchanged; no timer warnings are globally suppressed.
- Added explicit optional dependency status and install commands for faster-whisper/CTranslate2, OCR packages, and VieNeu to runtime diagnostics.
- Added an opt-in Windows installer for the ASR/OCR/VieNeu optional extras; it does not download model weights.
- Added regression tests for Qt message classification and missing optional packages.
