# VNVoice Studio RC1092 · Upgraded Architecture & Composer Slideshow

Phiên bản hiện tại: **`18.0.269rc1092`** (đồng bộ giữa `pyproject.toml`, `src/vnvoice/__init__.py` và `src/vnvoice/api.py`).

## Thay đổi nổi bật trong bản nâng cấp này
- **Chuyển Ảnh tĩnh & Slideshow JSON sang đúng tab `Ghép video & audio`**:
  - Tab **Ghép video & audio** (`long_video_workspace.py` + `long_video_composer.py`) nay hỗ trợ trực tiếp video, ảnh tĩnh (`.png/.jpg/.jpeg/.webp/.bmp`) và manifest slideshow `.json` (`start`/`end` hoặc `duration`).
  - Hỗ trợ **chuyển cảnh dissolve (`xfade`)** có fallback tự động sang *fade-through-black* khi FFmpeg không hỗ trợ.
  - Bổ sung menu **Tạo slideshow JSON từ nhiều ảnh…** và **Xem timeline slideshow đang chọn** ngay trong khu vực Nguồn của tab **Ghép video & audio**.
  - Tab **Video lồng tiếng** (`_video_tab` trong `main.py`) đã được dọn bỏ trường `Ảnh / Slideshow` đặt nhầm trước đó (phiên tự lưu cũ có `still_image` sẽ hiện nhắc chuyển sang tab **Ghép video & audio**).
- **Nâng cấp lõi kỹ thuật**:
  - `src/vnvoice/slideshow_engine.py`: tách engine slideshow/ảnh tĩnh dùng chung cho cả composer và `video_mixer.py` (giữ tương thích ngược).
  - `src/vnvoice/api.py`: dùng FastAPI `lifespan` thay `on_event`, đồng bộ `__version__`, giới hạn thư mục `reference_audio` khi mở API qua mạng, tự dọn file `api_*.wav` tạm bằng `BackgroundTasks`, không lộ `str(exc)` ở lỗi 500.
  - `src/vnvoice/db.py`: bật `WAL` + `busy_timeout=5000`, đóng connection đúng cách qua context manager, thêm index `idx_jobs_created_at`, giới hạn `list_jobs(limit)`.
  - `src/vnvoice/service.py`: khởi tạo lười `VieNeuEngine` qua `get_engine()` + `_LazyEngineProxy` (không tạo engine lúc import).
  - `src/vnvoice/config.py`: hỗ trợ `VNVOICE_NO_IMPORT_MKDIR=1` cho unit test cô lập.
  - Khung subpackage không phá vỡ tương thích ngược: `vnvoice.core`, `vnvoice.tts`, `vnvoice.video`, `vnvoice.asr`, `vnvoice.ui`.
  - Bổ sung `.github/workflows/ci.yml`, `scripts/cleanup_repo.ps1` / `.sh`, và `scripts/benchmark_hardware.py`.

## Nâng cấp thông minh v2 (tham khảo pyVideoTrans & VideoLingo)
- **Ghép video & audio (`long_video_workspace.py` + `slideshow_engine.py`)**:
  - **Auto-Chapter Sync**: tự gắn ảnh khớp chính xác ranh giới từng chương audio, không cần viết JSON tay.
  - **Ken Burns (`off` / `subtle` / `medium`)**: chuyển động zoom chậm nhẹ cho ảnh tĩnh/slideshow.
  - **Thanh tiến trình đáy video**: phủ progress bar mảnh đồng bộ theo thời lượng toàn video.
  - **Nền mờ thông minh (Smart Blur Fill)**: tự chuyển sang `blur` khi ảnh/video lệch tỷ lệ > 1.18× so với khung xuất.
  - **Gói đăng YouTube**: tự xuất kèm `*_chapters.txt` và ảnh bìa `*_thumb.jpg`.
  - **Kiểm tra nhanh trước khi xuất (Preflight)** & **Tự chọn cấu hình theo máy (`detect_hardware_profile`)**.
- **Xử lý văn bản & lồng tiếng (`smart_text_studio.py`)**:
  - **Glossary phát âm theo dự án** (`JSON`/`CSV`, ưu tiên cụm dài, hỗ trợ whole-word Unicode).
  - **Chia phụ đề tiếng Việt kiểu Netflix** (`segment_vietnamese_subtitles` + `balance_subtitle_lines` + `assign_cue_timings`).
  - **Smart Fit Timing** (`plan_smart_fit_timing` + `build_atempo_filter`).
- **Resume theo chương (`smart_runtime.ResumeLedger`)**: checkpoint JSON nguyên tử để chạy tiếp sau gián đoạn.

---

# VNVoice Studio RC1086 · Multi-Evidence Recognition Intelligence

**Checkpoint mới nhất – chưa nghiệm thu:** [Recognition Integrity & Coherent Background: replay, DSP, hồi quy và cổng video dài](docs/RC1086_RECOGNITION_INTEGRITY_VI.md).

[Hướng dẫn cài đặt, sử dụng, số đo và giới hạn](docs/RC1086_REVIEW_CPU_VI.md) · [Kết quả kiểm tra](reports/rc1086_review/RESULTS.md)

Mã nguồn kiểm thử 18.0.268rc1086. Giải nén riêng, cài bằng INSTALL.bat rồi chạy START_VNVOICE.vbs. Model và runtime Windows không nằm trong gói. Các bản ghi phía dưới là lịch sử.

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

## RC1071 · Narrative Engine 2.13 / Native Boundary Integrity (ứng viên)

[Phạm vi, benchmark và giới hạn](docs/RC1071_POSTPOSED_BOUNDARY_VI.md) · VERIFY_RC1071.bat · BENCHMARK_RC1071_STORY.bat · BENCHMARK_RC1071_BOUNDARY_REPLAY.bat

## RC1070 · Narrative Engine 2.12 (ứng viên)

[Phạm vi, benchmark và giới hạn](docs/RC1070_TARGET_CONTEXT_VI.md) · VERIFY_RC1070.bat · BENCHMARK_RC1070_STORY.bat · BENCHMARK_RC1070_CONTEXT_REPLAY.bat

## RC1066 · Narrative Engine 2.6 (ứng viên)

[Phạm vi, benchmark và giới hạn](docs/RC1066_ENGINE26_SOURCE_REGISTRY.md) · VERIFY_RC1066.bat · BENCHMARK_RC1066_ENGINE26.bat

## RC1066 · Narrative Engine 2.5 (ứng viên)

[Hướng dẫn, benchmark và giới hạn](docs/RC1066_ENGINE25_SOURCE_STATE.md) · VERIFY_RC1066.bat · BENCHMARK_RC1066_ENGINE25.bat

## RC1065 · Adaptive Offline Translation

[Hướng dẫn và giới hạn](docs/RC1065_VI.md) · VERIFY_RC1065.bat · BENCHMARK_RC1065_TRANSLATION.bat

## RC1064 · Long-Story Semantic Intelligence

[Hướng dẫn và giới hạn](docs/RC1064_VI.md) · VERIFY_RC1064.bat

## RC1063 · Speaker Identity Resolution

[Hướng dẫn và giới hạn](docs/RC1063_VI.md) · VERIFY_RC1063.bat

## RC1062 · Speech Completeness Intelligence

[Hướng dẫn và giới hạn](docs/RC1062_VI.md) · VERIFY_RC1062.bat

## RC1061 · Intelligent Recognition Director

[Hướng dẫn và giới hạn](docs/RC1061_VI.md) · VERIFY_RC1061.bat · BENCHMARK_RC1061_DIRECTOR.bat

## RC1060 · Comprehensive Quality Acceptance

[Hướng dẫn và giới hạn](docs/RC1060_VI.md) · VERIFY_RC1060.bat · SCORE_QUALITY_RC1060.bat

## RC1059 · CPU Performance Engineering

[Hướng dẫn và giới hạn](docs/RC1059_VI.md) · VERIFY_RC1059.bat · BENCHMARK_RC1059_CPU.bat

## RC1058 · Unified Smart Workspace

[Hướng dẫn và giới hạn](docs/RC1058_VI.md) · VERIFY_RC1058.bat

## RC1057 · Temporal Visual Reconstruction

[Hướng dẫn và giới hạn](docs/RC1057_VI.md) · VERIFY_RC1057.bat · BENCHMARK_RC1057_TEMPORAL.bat

## RC1056 · Natural Voice Director

[Hướng dẫn và giới hạn](docs/RC1056_VI.md) · VERIFY_RC1056.bat · BENCHMARK_RC1056_VOICE.bat

## RC1055 · Offline Translation Production

[Hướng dẫn và giới hạn](docs/RC1055_VI.md) · INSTALL_HYMT.bat (tùy chọn) · VERIFY_HYMT.bat · VERIFY_RC1055.bat

## RC1054 · Deep Narrative Intelligence

[Hướng dẫn và giới hạn](docs/RC1054_VI.md) · VERIFY_RC1054.bat

## RC1053 · Cross-Scene Speaker Intelligence

[Hướng dẫn và giới hạn](docs/RC1053_VI.md) · VERIFY_RC1053.bat · BENCHMARK_RC1053_SPEAKER.bat

## RC1052 · Adaptive Acoustic Recovery

[Hướng dẫn và giới hạn](docs/RC1052_VI.md) · VERIFY_RC1052.bat · BENCHMARK_RC1052_ACOUSTIC.bat

## RC1051 · Recognition Architecture Consolidation

[Hướng dẫn và giới hạn](docs/RC1051_VI.md) · VERIFY_RC1051.bat · BENCHMARK_RC1051_GEOMETRY.bat

## RC1050 · Integrated Production Acceptance

[Hướng dẫn và giới hạn](docs/RC1050_VI.md) · VERIFY_RC1050.bat

## RC1049 · Deep Runtime Optimization

[Hướng dẫn và giới hạn](docs/RC1049_VI.md) · VERIFY_RC1049.bat · BENCHMARK_RC1049_RUNTIME.bat

## RC1048 · Professional Workspace Redesign

[Hướng dẫn và giới hạn](docs/RC1048_VI.md) · VERIFY_RC1048.bat · BENCHMARK_RC1048_WORKSPACE.bat

## RC1047 · Motion-Aware Visual Recovery

[Hướng dẫn và giới hạn](docs/RC1047_VI.md) · VERIFY_RC1047.bat · BENCHMARK_RC1047_MOTION.bat

## RC1046 · Intelligent Voice Production

[Hướng dẫn và giới hạn](docs/RC1046_VI.md) · VERIFY_RC1046.bat

## RC1045 · Semantic Translation Intelligence

[Hướng dẫn và giới hạn](docs/RC1045_VI.md) · VERIFY_RC1045.bat

## RC1044 · Advanced Narrative Reasoning

[Hướng dẫn và giới hạn](docs/RC1044_VI.md) · VERIFY_RC1044.bat

## RC1043 · Contextual Speaker Intelligence

[Hướng dẫn và giới hạn](docs/RC1043_VI.md) · VERIFY_RC1043.bat · BENCHMARK_RC1043_CONTEXTUAL.bat

## RC1042 · Adaptive Multi-Engine Intelligence

[Hướng dẫn và giới hạn](docs/RC1042_VI.md) · VERIFY_RC1042.bat · BENCHMARK_RC1042_MULTI_ENGINE.bat

## RC1041 · Autonomous Recognition Intelligence

[Hướng dẫn và giới hạn](docs/RC1041_VI.md) · VERIFY_RC1041.bat · BENCHMARK_RC1041_AUTONOMOUS.bat

## RC1040 · Production System Acceptance

[Hướng dẫn và giới hạn](docs/RC1040_VI.md) · VERIFY_RC1040.bat · VERIFY_PRODUCTION.bat

## RC1039 · Performance Intelligence

[Hướng dẫn và giới hạn](docs/RC1039_VI.md) · VERIFY_RC1039.bat · BENCHMARK_RC1039_FINGERPRINTS.bat

## RC1038 · Unified Professional Workspace

[Hướng dẫn và giới hạn](docs/RC1038_VI.md) · VERIFY_RC1038.bat · BENCHMARK_RC1038_WORKSPACE.bat

## RC1037 · Temporal Visual Intelligence

[Hướng dẫn và giới hạn](docs/RC1037_VI.md) · VERIFY_RC1037.bat · BENCHMARK_RC1037_TEMPORAL.bat

## RC1036 · Natural Speech Intelligence

[Hướng dẫn và giới hạn](docs/RC1036_VI.md) · VERIFY_RC1036.bat · BENCHMARK_RC1036_NATURAL.bat

## RC1035 · Offline Language Intelligence

[Hướng dẫn và giới hạn](docs/RC1035_VI.md) · VERIFY_RC1035.bat · BENCHMARK_RC1035_IDENTITY.bat

## RC1034 · Long Story Intelligence

[Hướng dẫn và giới hạn](docs/RC1034_VI.md) · VERIFY_RC1034.bat

## RC1027 · Semantic Dubbing Intelligence

[Hướng dẫn và giới hạn](docs/RC1027_VI.md) · VERIFY_RC1027.bat

## RC1026 · Contextual Language Intelligence

[Hướng dẫn và giới hạn](docs/RC1026_VI.md) · VERIFY_RC1026.bat

## RC1025 · Persistent Character Intelligence

[Hướng dẫn và giới hạn](docs/RC1025_VI.md) · VERIFY_RC1025.bat

## RC1024 · Adaptive Recognition Intelligence

[Hướng dẫn và giới hạn](docs/RC1024_VI.md) · VERIFY_RC1024.bat

## RC1023 · Unified Speech Evidence

[Hướng dẫn và giới hạn](docs/RC1023_VI.md) · VERIFY_RC1023.bat

## RC1022 · Production Release Candidate (chưa chứng nhận)

[Hướng dẫn và giới hạn](docs/RC1022_VI.md) · VERIFY_RC1022.bat

## RC1021 · System Architecture Consolidation

[Hướng dẫn và giới hạn](docs/RC1021_VI.md) · VERIFY_RC1021.bat

## RC1018 · Professional Media Workspace

[Hướng dẫn và giới hạn](docs/RC1018_VI.md) · VERIFY_RC1018.bat

## RC1017 · Visual & Subtitle Intelligence

[Hướng dẫn và giới hạn](docs/RC1017_VI.md) · VERIFY_RC1017.bat

## RC1016 · Natural Adaptive Dubbing

[Hướng dẫn và giới hạn](docs/RC1016_VI.md) · VERIFY_RC1016.bat

## RC1015 · Contextual Translation Engine

[Hướng dẫn và giới hạn](docs/RC1015_VI.md) · VERIFY_RC1015.bat · BENCHMARK_RC1015_LOCAL_TRANSLATION.bat

## RC1013 · Speaker Identity Intelligence

[Hướng dẫn và giới hạn](docs/RC1013_VI.md) · VERIFY_RC1013.bat

## RC1012 · Precision Recognition Acceptance

[Hướng dẫn và giới hạn](docs/RC1012_VI.md) · VERIFY_RC1012.bat

## RC1011 · Cấu hình nhận dạng và bằng chứng âm học

[Hướng dẫn, benchmark và giới hạn](docs/RC1011_VI.md) · VERIFY_RC1011.bat · VERIFY_WORKSPACE.bat

## RC1010 · Điều phối phục hồi lời thoại và checkpoint

[Hướng dẫn, benchmark và giới hạn](docs/RC1010_VI.md) · VERIFY_RC1010.bat

## RC1008 · Tiếp tục phục hồi lời thoại theo từng lượt

[Hướng dẫn và số đo](docs/RC1008_VI.md) · VERIFY_RC1008.bat

## RC1007 · Biên tập video và đóng gói Windows

[Hướng dẫn và số đo](docs/RC1007_VI.md) · VERIFY_RC1007.bat

## RC1006 · Kiểm chứng lời đọc và ghép audiobook

[Hướng dẫn, thay đổi và kiểm thử](docs/RC1006_VI.md)

## RC1005 · Phân vai và dịch theo ngữ cảnh

[Hướng dẫn và giới hạn kiểm thử](docs/RC1005_VI.md)

## RC1004 · Kiểm chứng nhiều nhóm

[Hướng dẫn và kết quả đo](docs/RC1004_VI.md)

## RC1003 · Đối chiếu lời thoại và tối ưu biên tập

[Xem thay đổi và cách kiểm tra](docs/RC1003_VI.md)

## RC824 – Adaptive Acoustic Recovery Director
Tối ưu xếp hạng âm học và đối chứng cùng tín hiệu. Không cần model mới. Xem [báo cáo RC824](reports/RC824_ACOUSTIC_DIRECTOR.md).

## RC806 – Adaptive Performance Intelligence
Tối ưu I/O cache và kiểm tra dung lượng cho bộ ghép video dài. Không cần model mới. Chi tiết và giới hạn nghiệm thu: [RC806 report](reports/RC806_ADAPTIVE_PERFORMANCE.md).

## RC728 – Acoustic Evidence Memory

Cache LRU bằng chứng phổ âm thanh theo SHA-256 nội dung PCM, tối đa 256 kết quả, không giữ PCM. 93 kiểm thử đạt; benchmark lặp và chi phí cache lạnh xem báo cáo.

## RC727 – Adaptive Recognition

Tối ưu lựa chọn câu nghi vấn và ngân sách PCM; không đổi model, không tự sửa văn bản. 249 kiểm thử hồi quy đạt; chưa benchmark ASR thực tế hoặc nghiệm thu Windows.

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

## RC713 – Contextual Translation Intelligence

Prioritize recurring same-speaker source examples; normalize language codes for translation audit. See reports/RC713_CONTEXTUAL_TRANSLATION.md.

## RC712 – Autonomous Speaker Intelligence

Điều phối đối chứng giọng theo rủi ro, không tự đổi vai. Xem reports/RC712_SPEAKER_INTELLIGENCE.md.

## RC701 – Adaptive Recovery Continuation

Tiếp tục phục hồi vùng chưa thử trong ngân sách; checkpoint dừng giới hạn theo bằng chứng. Xem reports/RC701_ADAPTIVE_COMPLETION.md.

## RC699 – Contextual Completion Workspace

One context-recommended command, grouped alternatives, compact gap navigation. See reports/RC699_COMPLETION_WORKSPACE.md.

## RC691 – Professional Workspace Consolidation

Balanced compact command rows and deferred reflow on visibility/style/layout changes. No ASR/TTS changes. Qt geometry not verified.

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

# RC672 – Intelligent Audio Quality Director

- Hiệu chỉnh lệch DC có điều kiện trên bản đối chiếu âm thanh, giữ nguyên PCM gốc và timecode. Xem reports/RC672_AUDIO_QUALITY.md.

# RC668 – Persistent Unified Completion Pipeline

- Thu thập tự động theo nhóm có giới hạn, lưu và khôi phục đề xuất hỗn hợp theo snapshot, duyệt chung trước khi chỉnh sửa. Xem docs/RC668_PERSISTENT_UNIFIED_COMPLETION_VI.md.

# RC667 – Intelligent Unified Review Director

- Thu thập đề xuất ba loại, duyệt tập trung có lọc, kiểm tra xung đột và áp dụng giao dịch hỗn hợp; rollback nếu lưu snapshot phiên thất bại. Xem docs/RC667_UNIFIED_REVIEW_DIRECTOR_VI.md.

# RC666 – Unified Subtitle Transaction Intelligence

- Dùng chung rollback snapshot cho ba luồng chỉnh sửa; kiểm tra kế hoạch và kết quả ghi timecode. Bộ lập kế hoạch hỗn hợp chưa nối GUI. 97 kiểm thử đạt, 1 bỏ qua. Xem docs/RC666_UNIFIED_SUBTITLE_TRANSACTION_VI.md.

# RC665 – Unified Subtitle Review Workspace

- Dùng chung giao diện duyệt phục hồi và nội dung, nghe nguồn trực tiếp, lịch sử hoàn tác nội dung và rollback khi chèn lỗi. 128 kiểm thử đạt, 2 bỏ qua. Xem docs/RC665_UNIFIED_SUBTITLE_REVIEW_VI.md.

# RC664 – Bounded Subtitle Revalidation

- Kiểm tra lại timecode tối đa một lần sau phục hồi thay đổi phụ đề; lưu thời gian công đoạn, chống callback trùng.
- Chi tiết: docs/RC664_SUBTITLE_REVALIDATION_VI.md.

# RC663 – Autonomous Subtitle Completion Pipeline

- Thêm quy trình hoàn thiện có duyệt và checkpoint theo công đoạn. 100 kiểm thử chọn lọc đạt.
- Phạm vi và giới hạn: docs/RC663_AUTONOMOUS_SUBTITLE_COMPLETION_VI.md.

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

# RC648 – Hoàn thiện phụ đề

Sau nhận dạng hoặc bổ sung thành công, hộp hướng dẫn xuất hiện khi hàng đợi rảnh. Mở lại bất cứ lúc nào từ Biên tập → Phục hồi lời thoại → Hoàn thiện phụ đề. Chọn phục hồi nếu còn vùng nghi thiếu; kiểm chứng nguyên ngữ, căn timecode và kiểm tra cấu trúc trước khi xuất lại. Chọn model Whisper đã cài và ngôn ngữ nguồn cụ thể để kiểm chứng nội dung. Không cần tải model mới. Phụ đề tự xuất ban đầu chưa phải bản nghiệm thu cuối; xuất lại sau chỉnh sửa. Các vùng thiếu dưới ngưỡng 100 ms hoặc lỗi bên trong câu vẫn có thể tồn tại. Không có vùng nghi thiếu không đồng nghĩa độ chính xác 100%.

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

## RC580 – Unified Recognition Budget (candidate)

Hoàn trả ngân sách vùng đối chứng bị từ chối, xét vùng ngắn hơn còn phù hợp. Xem docs/RC580_AUDIT_VI.md.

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

## RC565 – Intelligent OCR Optimization

Tối ưu OCR Tesseract chế độ Cân bằng, giữ mật độ lấy mẫu; tái sử dụng khóa cache ảnh và sửa thống kê lượt OCR. Không thêm model. Xem `docs/RC565_AUDIT_VI.md`, `reports/RC565_TESTS.txt` và `reports/RC565_BENCHMARK.json`. Chưa nghiệm thu Windows/model thật.

## RC564 – Unified Processing Optimization

Tái sử dụng PCM giữa ASR và đối chứng phân vai, bỏ lượt đọc vùng trùng. Không thêm model; xem `docs/RC564_AUDIT_VI.md` và `reports/RC564_TESTS.txt`. Chưa nghiệm thu Windows/model thật.

## RC563 – Dirty-region Timeline & Preview Consolidation

Bản ứng viên tối ưu Timeline/Preview, không cần model mới. Xem `docs/RC563_AUDIT_VI.md` và `reports/RC563_TESTS.txt`. Chưa nghiệm thu Windows/model thật.

## RC562 – Runtime & Casting Consolidation

Bản ứng viên mã nguồn: sửa vòng đời TTS và giảm công việc giao diện phân vai dư thừa; không cần model mới. Xem `docs/RC562_AUDIT_VI.md` và `reports/RC562_TESTS.txt`. Chưa nghiệm thu Windows/model thật.

## RC497 – Adaptive Acoustic Analysis (experimental)

Kiểm chứng mẫu giọng nhỏ có điều kiện bằng VAD, chẩn đoán chênh lệch năng lượng vùng trong/ngoài VAD và ưu tiên mẫu thay thế. Xem reports/RC497_ADAPTIVE_ACOUSTIC.md.

## RC496 – Shared Acoustic Evidence (experimental)

Tối ưu cache VAD dùng chung, chống suy luận trùng đồng thời và bảo vệ dữ liệu cache. Xem `reports/RC496_SHARED_VAD.md`.

## RC495 – Speech Quality Intelligence (experimental)

Đối chứng giọng sử dụng thêm Silero VAD có sẵn trong Faster-Whisper. Xem `reports/RC495_SPEECH_QUALITY.md` về phạm vi và giới hạn nghiệm thu.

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

# RC245 – Smart Dialogue Inspector

Thêm điều hướng vùng nghi thiếu trước/sau, tự cuộn Timeline giữ nguyên zoom, nhận dạng hàng loạt từ Inspector, thống kê độ phủ bằng chứng và tái sử dụng vùng VAD đúng nguồn khi quét bù. Xem `reports/rc245_release.md`.

# RC244 – Dialogue Evidence Workspace

Tối ưu truy vấn vùng lời nói VAD/Sherpa theo viewport, ưu tiên vùng nghi thiếu khi chọn, thống kê thời lượng bằng chứng và quét trực tiếp từ Inspector. Xem `reports/rc244_release.md`.

# RC243 – Recognition & Speaker Accuracy

Chọn Q8 v1/v2 trong giao diện, kiểm tra lại Nam/Nữ theo câu được chọn và tách cụm embedding thử nghiệm. Xem `reports/rc243_release.md`.

# RC242 – Recognition Quality Simplification

Tinh giản chất lượng nhận dạng 8 → 5; Batch CPU chỉ còn trong công cụ đối chứng. Xem `reports/rc242_release.md`.

# RC241 – Speaker Intelligence Pro

Xem `reports/rc241_release.md`.

# RC240 – Precision Dialogue Recovery

Xem `reports/rc240_release.md` để biết thay đổi và giới hạn nghiệm thu.

## RC239 – Professional Media Workspace

- Chỉ mục phụ đề theo viewport, gom peak waveform theo pixel, proxy 360/540/720p và bỏ filter audio unity không cần thiết. 2577 test đạt, 7 bỏ qua. Xem `reports/rc239_release.md`.

## RC238 – Adaptive Voice & Dubbing Intelligence

- Chuẩn hóa PCM 1x không qua FFmpeg khi tương thích; xuất nguyên tử, tái sử dụng TTS trong tác vụ không checkpoint, xử lý phản hồi dịch thiếu câu theo stack. 2570 test đạt, 7 bỏ qua; xem `reports/rc238_release.md` và `reports/rc238_pcm_ab.json`.

## RC237 – Advanced Recognition Intelligence

Tối ưu ASR/VAD, ngân sách kiểm chứng, OCR theo lô, CTC và phân tích nhiều mẫu đặc trưng giọng. Giữ nền tảng RC236, không thêm engine/dependency. Xem `reports/rc237_release.md`, `reports/rc237_algorithm_ab.json` và `reports/rc237_regression/summary.json`. 2.564 test đạt; Windows/model thật/Portable cần nghiệm thu.

## RC236 – Unified Performance Foundation / Recovery & Process Hardening

Bản RC236 cập nhật cùng mốc: phục hồi giao dịch sao chép giọng bằng nhật ký SQLite và SHA-256, kiểm soát cây worker bằng Windows Job Object, sửa entry point phân vai cho executable đóng gói. Không thêm engine/dependency. Xem `reports/rc236_hardening.md` và kết quả kiểm thử cuối. Mã nguồn ứng viên nghiệm thu, chưa chứng nhận Windows 11, model thật hoặc Portable Offline.

## RC236 – Unified Performance Foundation (bản cập nhật hoàn thiện)

Điều phối GUI/API/worker chung thư mục dữ liệu, kiểm tra worker mồ côi, ngân sách CPU toàn tác vụ, cache Whisper/RapidOCR, vòng đời TTS, lịch sử RAM, ETA có điều kiện và sao chép thư viện nền. Xem `reports/rc236_completion.md` và `reports/rc236_release.md` (bản RC236 ban đầu). Chưa nghiệm thu Windows 11/model thật/Portable Offline.

## RC235 – Performance & Quality Acceptance

Tối ưu chấm sai số văn bản chính xác, kiểm tra số liệu benchmark và hỗ trợ nghiệm thu theo nhóm test độc lập. Xem `reports/rc235_release.md`. Chưa nghiệm thu Production toàn diện.

## RC234 – Intelligent Workspace

Trung tâm tác vụ thu thập dữ liệu nền; hiển thị thời gian chờ/xử lý thực; preset Cân bằng CPU giữ ngôn ngữ nguồn; kiểm tra tùy chọn trước khi áp dụng. Xem `reports/rc234_release.md`.

## RC233 – Adaptive Audio Intelligence

Sửa phục hồi cache giọng tùy chỉnh, tối ưu quét khoảng đệm PCM từ hai đầu, bảo vệ hủy tác vụ và kiểm tra đuôi âm thanh. Xem `reports/rc233_release.md`.

## RC232 – Deep Recognition Optimization

Cache bằng chứng đối chứng trong RAM tối đa 32 mục mỗi phiên kiểm chứng, kiểm tra PCM đọc thiếu và chồng lấn trong nhóm câu phục hồi. Không đổi thông số AI. Xem `reports/rc232_release.md`.

## RC231 – Adaptive Resource Intelligence

Tái sử dụng model Whisper kiểm chứng vùng/câu khi đủ RAM, thống kê lượt nạp và cache, cập nhật tên EXE Portable. Xem `reports/rc231_release.md`. Chưa nghiệm thu Windows 11 và model AI thực tế.

## RC230 – Production Optimization

Củng cố an toàn cache, quota và tự phục hồi audiobook. Đây là bản mã nguồn ứng viên, chưa nghiệm thu production trên Windows 11. Xem `reports/rc230_release.md` và chạy `VERIFY_PRODUCTION.bat --output reports\rc230_windows --tests --models --speech "D:\sample.wav"` (thay đường dẫn WAV thật, thư mục báo cáo phải chưa tồn tại).

# RC228 – Intelligent TTS & Audio Director

- Validate only the private fitted-cache snapshot (checksum, format, samples and measured overflow still required); cancellation in fitting/recovery and strict sample-read checks; reject non-finite cue boundaries before synthesis; protect registered voice reference metadata during checkpointed rendering. Report actual base synthesis, cache reuse, edge trimming and internal pause recovery in timing review. 109 selected tests passed; full native/AI benchmarks and Windows/Portable acceptance pending.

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

## RC168 – Adaptive Memory & Production Performance

Theo dõi RSS tại checkpoint đoạn TTS mới, tái khởi động worker tối đa một lần khi đủ RAM; bổ sung đo TTS/kiểm chứng/ghép audio, giảm kiểm tra tín hiệu lặp. 138 kiểm thử chọn lọc đạt. Chưa nghiệm thu model thật/Windows. Xem `docs/RC168_ADAPTIVE_MEMORY_PERFORMANCE_VI.md`, `reports/RC168_VALIDATION.md`.

## RC167 – Intelligent Audiobook Editing Workspace

Sửa từng đoạn, lưu bản sửa JSON riêng, nghe WAV checkpoint đúng nội dung/giọng, tái sử dụng audio gốc cho đoạn không đổi. Kiểm tra hash chương và đoạn, bảo toàn đầu ra nguyên bản. 132 kiểm thử chọn lọc đạt; chưa nghiệm thu GUI Windows/model thật. Xem `docs/RC167_AUDIOBOOK_EDITING_VI.md` và `reports/RC167_VALIDATION.md`.

# RC163 – Professional Video Workspace & Document Structure Intelligence

Tối ưu thumbnail timeline và cấu trúc đọc DOCX/EPUB/TXT/PDF, bảo toàn checkpoint và worker audiobook RC162. Xem `docs/RC163_DOCUMENT_STRUCTURE_WORKSPACE_VI.md` và `reports/RC163_VALIDATION.md`.

# RC162 – Document Production & Memory Intelligence

Nâng Tài liệu thành phân hệ sản xuất: PDF trích chữ/OCR chọn lọc, checkpoint trang và chương, tiến độ toàn sách, worker TTS độc lập và xuất audio trực tiếp. Tiếp tục tối ưu xóa phụ đề bằng tái sử dụng metadata. Xem `docs/RC162_DOCUMENT_PRODUCTION_VI.md` và `reports/RC162_VALIDATION.md`.

# RC161 – Precision Dubbing & TTS Memory Protection

Bảo vệ RAM theo ranh giới suy luận, tiếp tục audiobook từ checkpoint, thu hồi model khi ghép audio và giảm tái tạo câu lồng tiếng. Xem `docs/RC161_PRECISION_DUBBING_MEMORY_VI.md`.

# RC160 – Contextual Translation Intelligence

Ngữ cảnh theo ID/người nói, gợi ý độ dài tiếng Việt cho lồng tiếng, cảnh báo chất lượng và cache dịch tùy chọn. Xem `docs/RC160_CONTEXTUAL_TRANSLATION_VI.md` và `reports/RC160_VALIDATION.md`.

# RC159 – Speaker Identity & Voice Output Control

Bật/tắt sử dụng giọng phân vai độc lập trong lồng tiếng và cấu hình hàng loạt; giữ nguyên dữ liệu phân vai. Xem `docs/RC159_VOICE_OUTPUT_CONTROL_VI.md` và `reports/RC159_VALIDATION.md`.

# RC158 – Unified Timing Authority

Tách bằng chứng thời gian OCR/ASR, báo cáo thời gian phát TTS đo thực và cân bằng audio chủ động trong ±350 ms để giảm tốc độ cực đại. Xem `docs/RC158_UNIFIED_TIMING_VI.md` và `reports/RC158_VALIDATION.md`.

# RC157 – Adaptive Hybrid Intelligence & Dubbing Reflow

Xem `docs/RC157_ADAPTIVE_HYBRID_VI.md` và `reports/RC157_VALIDATION.md`.

# RC156 – Adaptive Batch Recognition

Nhận dạng theo lô CPU thử nghiệm, chính sách RAM, fallback tuần tự, so sánh A/B và giảm thao tác Foreground không cần thiết. Xem `docs/RC156_ADAPTIVE_BATCH_RECOGNITION_VI.md` và `reports/RC156_VALIDATION.md`.

# RC155 – Foreground Subtitle & Adaptive Dubbing Intelligence

OCR theo sự kiện nét chữ (tùy chọn thử nghiệm), tự phục hồi câu TTS quá dài và sửa bốn hồi quy RC154. Xem `docs/RC155_FOREGROUND_ADAPTIVE_DUBBING_VI.md` và `reports/RC155_VALIDATION.md`.

# RC154 – Global Resource Director

Tối ưu điều phối tài nguyên và phục hồi tự động có giới hạn. Xem `docs/RC154_GLOBAL_RESOURCE_DIRECTOR_VI.md` và `reports/RC154_VALIDATION.md`.

# RC153 – Real Model Acceptance

Nghiệm thu nhiều clip, lặp bằng tiến trình độc lập, đo công đoạn và tài nguyên, so sánh A/B có điều kiện chất lượng. Xem `docs/RC153_REAL_MODEL_ACCEPTANCE_VI.md` và `reports/RC153_VALIDATION.md`.

# RC152 – Unified Recognition Workspace

Bộ chọn nguồn hợp nhất, tùy chọn theo ngữ cảnh, kế hoạch nhận dạng thống nhất và nhật ký hiệu năng tự động. Xem `docs/RC152_RECOGNITION_WORKSPACE_VI.md` và `reports/RC152_VALIDATION.md`.

# RC151 – Smart Hybrid Optimization

Hybrid Thông minh dùng lưới 8 FPS với nhóm OCR động, đối chứng hình ảnh chọn lọc và ngân sách inference liên thông khi phục hồi Hybrid được yêu cầu. Xem `reports/RC151_VALIDATION.md` và `docs/RC151_HYBRID_VI.md`.

# RC150 – Adaptive Inference Director

Ngân sách inference bổ sung dùng chung cho đường phục hồi chọn lọc Whisper, Sherpa và CTC. Xem `reports/RC150_VALIDATION.md`. Giữ cấu hình Thông minh + Tự động kiểm chứng theo vùng của RC149.

# RC149 – Recognition Pipeline Overhaul

Ưu tiên chế độ Thông minh + Tự động kiểm chứng theo vùng. Không phải tắt kiểm tra bỏ sót để tăng tốc: đường xử lý mới giới hạn lượt Whisper bổ sung và giữ các vùng chưa xác nhận trong báo cáo. Chế độ Chính xác/Speech-First vẫn chuyên sâu, có thể rất chậm. Xem `reports/RC149_VALIDATION.md` và `docs/RC149_RECOGNITION_VI.md`.

# RC148 – Dynamic Visual Recognition

Hybrid Thông minh dùng lưới 12 FPS, gom nhóm biến thiên ánh sáng đồng đều, OCR theo lô và xác nhận VAD từ vùng OCR tin cậy khi bật Speech-First/phủ lời. Xem `reports/RC148_VALIDATION.md` để biết giới hạn và kiểm thử.

# RC144 – Deep Hybrid Recognition

Hybrid chọn mức OCR theo chế độ nhận dạng, tinh chỉnh PTS chọn lọc, báo cáo bằng chứng và ngân sách phục hồi. Xem reports/RC144_VALIDATION.md.

# RC143 – Precision Timecode Intelligence

Chính xác: căn chỉnh hai đầu câu có bảo vệ âm tiết nhỏ, CTC tiếng Trung chọn lọc nếu model có sẵn. Xem reports/RC143_VALIDATION.md.

# RC142 – Adaptive Acoustic Intelligence

Thông minh: VAD bổ sung vùng giọng nhỏ, Beam theo cụm, kiểm chứng ưu tiên vùng có bằng chứng VAD. Chỉ kích hoạt thích ứng âm học khi dùng Thông minh + phủ lời/Speech-First. Giữ model sửa vùng ngắn nếu RAM cho phép. Xem `reports/RC142_VALIDATION.md` để biết kiểm thử và tồn đọng.

# RC141 – Intelligent Recognition Director

Chế độ Thông minh: kiểm chứng chọn lọc; Chính xác/Speech-First: đối chứng đầy đủ khi bật kiểm tra bỏ sót và tiền xử lý tự động. Xem `reports/RC141_VALIDATION.md`.

# RC98 – Refined Video Workspace (tinh giản giao diện)

- Một thanh công cụ Timeline; menu Biên tập và Lớp / tùy chọn thay các nút ít dùng.
- Thanh trên Nguồn, Thiết lập, Xử lý tự động, Xuất video. Ẩn dải tab thiết lập; mở nhóm theo menu.
- Preview và Inspector tinh giản, giảm nhãn trùng, giữ mọi thao tác hiện có. Không bổ sung dependency.
- Kiểm thử hồi quy: 1551 đạt, 6 bỏ qua, 0 lỗi. Xem reports/RC98_REFINED_VALIDATION.md; chưa nghiệm thu GUI Windows.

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

# RC87 – Intelligent Character Director

Đối chứng toàn video khi phân loại lại Nam/Nữ, bảo vệ bằng chứng lời nói và hiển thị chi tiết phân vai. Xem `reports/RC87_VALIDATION.md`.

# RC86 – Precision Acoustic & Speaker Recovery

Kiểm chứng ranh giới người nói trước phục hồi nhiều đoạn; tùy chọn CTC cục bộ cho câu phục hồi. Xem `reports/RC86_VALIDATION.md`.

# RC85 – Smart OCR Workflow & Cross-Cue Recovery

Lưu vùng OCR theo nguồn, lấy lại vùng từ tab xóa chữ, preview bất đồng bộ và phục hồi nhóm câu thiếu chữ có kiểm chứng. Xem `reports/RC85_VALIDATION.md`.

# RC84 – Smart Subtitle Region & Translation Workspace

Chọn vùng Hybrid bằng OCR lấy mẫu hoặc kéo khung vàng; tinh gọn giao diện Gemini. Xem `reports/RC84_VALIDATION.md`.

# RC83 – Intelligent Subtitle Recovery

ASR + OCR: đối chứng vùng nghi thiếu câu bằng SenseVoice và Paraformer, duyệt thủ công. Xem `reports/RC83_VALIDATION.md`.

# RC82 – Hybrid Subtitle Reconstruction

Nhận dạng → ASR + OCR…: chọn vùng chữ, lưu báo cáo JSON, duyệt đề xuất sửa. Chỉ tự ghép khi khớp đầy đủ; không tự thêm lời thoại. Xem `reports/RC82_VALIDATION.md`.

# RC81 – Coordinated AI Runtime & Speaker Cache

Xem `reports/RC81_VALIDATION.md`. Cache phân vai tự động; đặt `VNVOICE_DISABLE_SPEAKER_CACHE=1` trước khi mở ứng dụng để buộc phân vai lại.

# RC80 – Unified ASR Cache Workflow

Cache PCM cho Whisper/Sherpa và bằng chứng đối chứng SenseVoice/Paraformer; xem `reports/RC80_VALIDATION.md`. Bỏ chọn Tái sử dụng cache ASR để chạy lại từ đầu.

# RC79 – Smart ASR Cache & Runtime

Checkpoint ASR có checksum, dọn cache cũ và khởi tạo Sherpa theo nhu cầu. Xem reports/RC79_VALIDATION.md.

# RC78 – Lazy Media & Resource Coordination

Trình phát âm thanh và hai track Live Mixer khởi tạo khi cần; nhạc AI giải phóng TTS trước inference. Xem reports/RC78_VALIDATION.md.

# RC77 – Startup Lifecycle & Bounded ASR

Start with START_VNVOICE.vbs; if startup fails, use START_SAFE.vbs or RUN.bat. See reports/RC77_VALIDATION.md.

# RC75 – Speech Performance & Acceptance

Xem `reports/RC75_VALIDATION.md` và `examples/speech_benchmark_demo.json`.

# VNVoice Studio 18 – RC73 · Unified Speech & Speaker Alignment

- Đã loại bỏ HY-MT1.5, trình tải/cài model, runtime llama.cpp riêng cho dịch và tùy chọn dịch offline. Gemini vẫn hoạt động với API key và Internet.
- Batch không dịch tự động. Đặt SRT đã dịch cùng tên cạnh video trước khi tạo batch. Hàng đợi cũ yêu cầu dịch khác ngôn ngữ bị từ chối rõ ràng; tạo hàng đợi mới sau khi chuẩn bị phụ đề.
- Thiết kế · Âm thanh · Phụ đề: ba tab Âm thanh, Phụ đề, Xuất video; cửa sổ riêng cho nhân vật và cảm xúc; chỉ trang đang chọn chiếm chiều cao. Không có hoạt ảnh mới.
- Cài vào thư mục mới bằng INSTALL.bat, VERIFY.bat, START_VNVOICE.vbs. Không cần INSTALL_TRANSLATION.bat.
- Không tự xóa model đã tải ở bản cũ. Sau khi đóng ứng dụng cũ, có thể kiểm tra và xóa riêng models/translation, tools/translation, tools/llama_cpp nếu chỉ dùng cho dịch offline. Không xóa model nhạc GGUF, cache chung hoặc thư viện Python.
- Xem reports/RC73_VALIDATION.md để biết phạm vi kiểm thử và tồn đọng.

---

# VNVoice Studio 18.0 RC57 — Adaptive Performance & Responsive Workspace

Tác vụ → Hiệu năng → Đọc báo cáo hiệu năng: thời gian thực thi và RAM lấy mẫu của ứng dụng + tiến trình con. RC57 trì hoãn nạp Whisper tới khi thực sự cần inference. Xem [phạm vi RC57](reports/RC57_PERFORMANCE_VI.md) và [kiểm thử](reports/TEST_RESULTS_RC57.txt).

# VNVoice Studio 18.0 RC56 — Unified Workflow & Reliability

Tác vụ → Hàng đợi → Chi tiết batch: xem trạng thái, lỗi và đầu ra từng video. Batch dùng phụ đề đã dịch. Tiếp tục batch RC55 sẽ kiểm tra lại các mục thiếu dấu nhận dạng. Xem [phạm vi nâng cấp](reports/RC56_WORKFLOW_VI.md) và [kiểm thử](reports/TEST_RESULTS_RC56.txt).

# VNVoice Studio 18.0 RC55 — Theo dõi tài nguyên và tiếp tục batch

Trong **Tác vụ → Hàng đợi**, mục tài nguyên hiển thị RAM còn trống, RAM VNVoice đang dùng, dung lượng trống trên đĩa xuất và ngân sách luồng CPU. Khi tiếp tục batch, đầu ra đã hoàn tất và còn tồn tại được giữ lại. Video bị ngắt giữa xử lý được chạy lại qua checkpoint của quy trình.

# VNVoice Studio 18.0 RC54 — Duyệt vai và gán giọng

Trong **Nhận dạng & Dịch → Phân vai nhân vật**, chọn **Duyệt vai và gán giọng**. Lọc câu chưa rõ, nhấp đúp để nghe tiếng gốc, chọn hoặc nhập vai và gán giọng TTS cho toàn vai. Khóa câu đã xác nhận để lần phân tích sau không đổi nhãn.

Chấm tập tham chiếu riêng cho tách người nói và nhãn nhóm giọng:
`python -m vnvoice.acceptance_metrics --casting tests/media/rc54/scoring_example.json`

# VNVoice Studio 18.0 RC53 — Timeline và hướng dẫn sử dụng

Mở **Tác vụ → Hướng dẫn sử dụng** để tra 11 chủ đề ngay trong ứng dụng. Có thể nhập từ khóa tiếng Việt có dấu hoặc không dấu rồi chọn chủ đề trong danh sách.

Trong **Video & Lồng tiếng → Biên tập video**, chọn một câu và kéo khối phụ đề trên timeline để xem mốc mới cùng khung hình. Kéo mép để chỉnh độ dài, thả chuột để ghi, nhấn Esc để bỏ lượt kéo. Ở màn hình xóa phụ đề nhiều vùng, thu gọn **Lịch vùng xử lý** để dành diện tích cho preview.

# VNVoice Studio 18.0 RC52 — Căn chỉnh phụ đề và lồng tiếng

Trong **Video & Lồng tiếng → Biên tập video → Kiểm tra / Căn chỉnh**, chọn **Kiểm tra và căn chỉnh theo lời thoại…**. Chọn model Whisper đã cài. Với bản dịch, liên kết phụ đề nguyên ngữ trước nếu có. Khi nhận dạng xong, chọn dòng để nghe theo mốc cũ và mốc đề xuất. Đánh dấu các câu muốn sửa và nhấn **Áp dụng**. Có thể hoàn tác cả nhóm trong timeline.

Cùng menu có **Kiểm tra thời lượng TTS thực tế…**. Câu bị chặn trước bước co giãn hiện phần vượt khung của audio đầu vào theo mili giây. Câu đã được thử qua FFmpeg hiện độ vượt sau khi căn. Mẫu đối chiếu nằm ở `tests/media/rc52`. Báo cáo kết quả nằm ở `reports/RC52_TIMING_REVIEW.md`.

## VNVoice Studio 18.0 RC51

Bản mã nguồn Windows 11 x64, Python 3.11, CPU-only. RC51 tập trung vào an toàn phụ đề khi chạy tác vụ nền, trộn và xuất video, xóa phụ đề gốc và theo dõi tác vụ.

- [Rà soát quy trình và phạm vi nghiệm thu RC51](reports/WORKFLOW_RC51_VI.md)
- [Kết quả kiểm thử RC51](reports/TEST_RESULTS_RC51.txt)

Sau khi cài, mở `START_VNVOICE.vbs` để chạy không có cửa sổ console. Các mục bên dưới lưu hướng dẫn và lịch sử của các bản trước.

## Hướng dẫn nền tảng RC6.5

Bản nâng cấp nền tảng từ 17.0 RC6.1. Chưa phải Production Edition.
Windows 11 x64, Python 3.11, CPU-only. Giữ các chức năng và dữ liệu hiện có.

## Cài đặt
Giải nén vào thư mục mới. Mở PowerShell tại thư mục VNVoice:

```powershell
.\INSTALL.bat
.\INSTALL_MODELS.bat
.\RUN.bat
```

OCR tài liệu tùy chọn: `.\INSTALL.bat -OCR`. Công cụ build: `.\INSTALL.bat -Build`.
Nếu cần tạo lại lockfile: `.\INSTALL.bat -RefreshLock`.
Cài đặt lần đầu cần Internet; lockfile được tạo trên máy đích nếu chưa có.
FFmpeg tự tải nếu không tìm thấy bộ FFmpeg/FFprobe hợp lệ; bản tải mới phải vượt kiểm tra SHA256 từ nhà cung cấp. Nếu tải checksum thất bại, trình cài đặt dừng thay vì bỏ qua xác minh. Có thể dùng bộ FFmpeg đã cài sẵn.

## Kiểm thử
` .\VERIFY.bat` kiểm tra engine và một nhóm test. Chạy toàn bộ: `.venv\Scripts\python.exe -m pytest -q`.

## Giới hạn
Chưa kiểm thử cài đặt Windows sạch, tải FFmpeg trực tiếp, model thật, giao diện Windows/DPI hoặc đóng gói portable. Chưa triển khai toàn bộ roadmap 18.0. Xem docs/18.0_STATUS.md và reports/18.0-validation.txt.

### RC3 — Professional Workspace
Incremental responsive layout update: adaptive sidebar, compact header, bounded preview heights and wrapping forms. Existing workflows retained. See reports/18.0rc3-validation.txt. Windows GUI/DPI testing is still required.

## RC4 – Precision ASR & Timecode
Conservative onset correction preserves audible initial syllables and cue metadata; incomplete word coverage falls back to segment timing. Precise and adaptive recognition retry bounded low-confidence spans using the selected model. PCM checks no longer depend on audioop. No new model required. Real speech accuracy and Windows runtime remain unverified.

RC6.3: dùng `.\INSTALL.bat -Models -FullTests` để cài và kiểm tra; `.\RUN.bat` không đồng bộ lại thư viện. PATH uv được lưu cho phiên shell mới. Timeline: kéo thân khối, Shift+kéo hoặc phím trái/phải (100 ms), Shift+phím (1 s). Thumbnail lặp theo ô cố định, không phải lấy mẫu mới theo zoom.

### RC6.5 model recovery
`INSTALL_MODELS.bat --model sherpa` downloads only Sherpa assets to the configured model directory. `INSTALL_MODELS.bat` defaults to Whisper Small and Sherpa. `INSTALL.bat -Models -FullTests` installs dependencies and the supported model bundle. VieNeu inference remains a separate check.

### RC6.5 — cập nhật đa vùng
Trong Xóa phụ đề, chọn **Đa vùng · Theo thời gian**. Mỗi dòng nhập `x,y,rộng,cao,bắt đầu,kết thúc` (pixel và giây), ví dụ `10,100,300,50,0,10`. Tối đa 32 vùng; cách biên ít nhất 1 pixel. Xem thử tại thời điểm mong muốn trước khi xuất. Đây là delogo, không tái tạo AI. Xem báo cáo `reports/RC65_RESTORATION_VALIDATION.md` để biết phạm vi đã kiểm thử và tồn đọng.

### Phân loại giọng Nam/Nữ bằng ONNX (bản phát triển)
Chạy `INSTALL_VOICE_CLASSIFIER.bat` một lần. Xem `docs/VOICE_CLASSIFIER_VI.md` và báo cáo trong `reports/`. Chưa phải RC7 hoàn chỉnh.

## OCR video – chuẩn bị engine
Chạy `INSTALL_OCR.bat` để cài Tesseract nếu thiếu và tải model Fast Trung giản thể + Anh. `INSTALL_OCR.bat --profile best --language chi_sim+eng` chọn Best. `INSTALL_OCR.bat --profile fast --language chi_sim+eng --offline` chỉ kiểm tra/reuse, không tải. `INSTALL_OCR.bat --profile fast --check` kiểm tra. Trong Tab Nhận dạng, chọn bộ model tương ứng và Chuẩn bị OCR. Chi tiết: reports/RC7_OCR_SETUP.md.

### Windows GUI launch (18.0.5rc12)
After INSTALL.bat, double-click `START_VNVOICE.vbs` to start with pythonw without a console. `RUN.bat` is the PowerShell/console diagnostic alternative. Startup and worker exceptions are logged in `%LOCALAPPDATA%\VNVoice\logs\startup.log`. If the native title bar is outside the screen, activate VNVoice and press Ctrl+Shift+F10. Windows Script Host must be enabled for VBS. See reports/RC7_NATIVE_WINDOW_STARTUP.md for limitations.

### RC7 rc13
See `docs/RC7_INTEGRATED_ACCEPTANCE_VI.md`. `VERIFY_DPI.bat` runs a Qt scale matrix; `BUILD_PORTABLE.bat` prepares a Windows onedir candidate. Neither is proof of clean Windows acceptance.

## RC62 — Signature Surface & Portable Candidate
Cài đặt → Giao diện → Hiệu ứng bề mặt: 12 kiểu tĩnh, thêm Enamel, Brushed, Prism, Velvet. Điều chỉnh cường độ hoặc chọn Matte để tắt. Không có hoạt ảnh. Hướng dẫn đóng gói cập nhật tại `portable_build/README_PORTABLE_VI.md`. Đây là ZIP mã nguồn, không phải Portable đã nghiệm thu.

RC77: Khôi phục phiên video bằng nút trong nhóm Nguồn video; không tự mở khi khởi động.

### RC164

Xem [hướng dẫn Semantic Narration](docs/RC164_UNIFIED_PRODUCTION_NARRATION_VI.md).

### RC165
- Kiểm tra đoạn theo chương, tạo lại đoạn chọn lọc và bảo toàn file chương khi tổng hợp thất bại. Xem [hướng dẫn RC165](docs/RC165_AUDIOBOOK_WORKSPACE_VI.md).

### RC166
- Kiểm tra chất lượng đoạn đọc, ASR chọn lọc và tự tiếp tục worker khi RAM phục hồi. Xem [hướng dẫn RC166](docs/RC166_NARRATION_QUALITY_MEMORY_VI.md).

### RC257
Lưu kích thước panel theo bố cục. Cấu hình xử lý tự động/hàng loạt hỗ trợ số người nói, Q8 v1/v2 và sửa cụm thử nghiệm; các tùy chọn được lưu vào hàng đợi. Xem reports/rc257_release.md.


### RC265 – Đo hiệu năng phân vai
Dùng `scripts/audit_speaker_binary.py` với video và phụ đề để xuất JSON. `performance` chứa thời gian phân vai Sherpa, đánh giá câu, phân loại và đối chứng; `binary_performance` chứa các công đoạn chi tiết và số lượt cache hit/miss. Thời gian lồng nhau không được cộng.


### RC538 – Optional visual speaker models

After `INSTALL.bat`, run `INSTALL_VISUAL_SPEAKER.bat` and `VERIFY_VISUAL_SPEAKER.bat`. For an explicit trusted-source CPU synthetic forward test run `VERIFY_VISUAL_SPEAKER.bat --smoke`. See `reports/RC538_VISUAL_MODEL_SETUP.md`.

### RC1066 Revision H — Cognitive Scene Reasoning
See `docs/RC1066_REVISION_H_COGNITIVE_SCENE.md` for measured scheduling improvements, reference labels, and real-Qwen benchmark instructions.

### RC1066 Revision P — Scoped Identity Authorization
See `docs/RC1066_REVISION_P_IDENTITY_AUTHORIZATION.md` for the evidence contract, replay benchmark and limitations.

### RC1066 — Narrative Understanding Engine 2.0 (ứng viên)
Nút mới **Đọc hiểu & phân vai AI** chạy toàn bộ luồng từ văn bản đến đề xuất theo cảnh. Xem `docs/RC1066_NARRATIVE_ENGINE2.md` về cấu hình, giới hạn và benchmark thật. Không thay model, không công bố cải thiện độ chính xác khi chưa nghiệm thu Qwen.

### RC1082 – ứng viên hoàn thiện toàn vẹn phiên
Xem [phạm vi và hướng dẫn kiểm tra](docs/RC1082_Completion_Integrity_VI.md).
Báo cáo kiểm tra hiện tại: `reports/rc1082_completion/acceptance.json`. Báo cáo `reports/rc1082/` là lịch sử RC1082 gốc. Chưa nghiệm thu production hoặc Portable Offline.

### RC1082 – ứng viên tích hợp ba chế độ phục hồi tự động
Xem [phạm vi và hướng dẫn nghiệm thu](docs/RC1082_Integrated_Recovery_VI.md).
Báo cáo hiện hành là `reports/rc1082_integrated/acceptance.json`. Hai thư mục báo cáo RC1082 và RC1082 Completion Integrity phía trên là lịch sử. Chưa nghiệm thu production hoặc Portable Offline.

### RC1082 – chốt phạm vi mã nguồn
Xem [kiểm tra media thực và giới hạn nghiệm thu](docs/RC1082_SOURCE_CLOSE_VI.md).
Báo cáo hiện hành: `reports/rc1082_source_close/acceptance.json`, `reports/rc1082_target_attempt/acceptance.json`. Nghiệm thu production vẫn chưa đạt.

### RC1083 – đối chứng phạm vi VAD và biên timecode
[Hướng dẫn, phạm vi và kiểm thử](docs/RC1083_TIMING_SCOPE_VI.md). Báo cáo hiện hành: `reports/rc1083_final_source/acceptance.json`. RC1082 Source Closure là baseline. Ứng viên mã nguồn; chưa chứng nhận production hoặc Portable Offline.

### RC1084 – Điều phối phục hồi theo từng vùng
[Phạm vi và nghiệm thu](docs/RC1084_REGION_ATTEMPT_VI.md). Báo cáo hiện hành: `reports/rc1084_source_gate/acceptance.json`, `reports/rc1084_target_attempt/acceptance.json`. Ứng viên mã nguồn, chưa chứng nhận Windows/Portable Offline.

### RC1085 – Quyết định phục hồi thích ứng
[Phạm vi và nghiệm thu](docs/RC1085_ADAPTIVE_DECISION_VI.md). Báo cáo hiện hành: `reports/rc1085_source_gate/acceptance.json`, `reports/rc1085_target_attempt/acceptance.json`. Ứng viên mã nguồn, chưa chứng nhận Windows/Portable Offline.

### RC1086 – Multi-Evidence Recognition Intelligence (source candidate)

[Phạm vi, giới hạn, hướng dẫn và nghiệm thu](docs/RC1086_MULTI_EVIDENCE_VI.md).
Báo cáo mới: `reports/rc1086_source_gate/acceptance.json`, `reports/rc1086_target_attempt/acceptance.json`.
Chưa chứng nhận production; không phải gói Portable Offline hoàn chỉnh.
"# https-github.com-Longtran216-vnvoice" 
"# TLVoice" 
"# TLVoice" 
"# TLVNVOICE" 
"# TLVNVOICE" 
"# TLVNVOICE" 
