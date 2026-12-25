# VNVoice RC2 – Báo cáo tái cấu trúc kiến trúc

## Tóm tắt

RC2 là bản tái cấu trúc tăng dần trên nền RC1. ZIP gốc và RC1 không bị ghi đè. Metadata package vẫn giữ `18.0.268rc1086` vì tên ZIP RC1089 không đủ để xác nhận một phiên bản phát hành mới.

## Thay đổi mã nguồn

### Tách Qt presentation primitives khỏi `main.py`

Đã chuyển các widget/view/helper cấp module khỏi `src/vnvoice/main.py` sang `src/vnvoice/main_widgets.py`, gồm nhóm layout/recognition controls, preview/status widgets, video overlay/view, audio preview, waveform và subtitle positioning canvas. `main.py` nhập lại các symbol này từ module mới; tên và hợp đồng sử dụng hiện tại được giữ nguyên.

| Chỉ số | Trước RC2 | Sau RC2 |
|---|---:|---:|
| `main.py` dòng | 13.845 | 12.786 |
| `main.py` bytes | 930.864 | 878.993 |
| `MainWindow` methods | 393 | 393 |
| Widget primitives mới | — | 1.088 dòng / 53.525 bytes |

Việc tách giảm độ phình của module điều phối và tạo ranh giới presentation riêng; không khẳng định tự thân việc này làm giảm RAM hoặc tăng FPS. `MainWindow` vẫn còn 12.472 dòng và 393 phương thức, nên việc trích xuất các workflow video/video-AI/settings sang controller/mixin là phần tiếp theo, cần được chia nhỏ theo hợp đồng signal/slot.

### Công cụ dependency audit

Thêm `scripts/audit_architecture.py`, xuất JSON và Markdown. Báo cáo phân biệt:

- Eager imports: import ở module scope.
- Full dependency graph: gồm cả import lazy trong hàm/lớp.
- Strongly-connected components: nhóm phụ thuộc vòng cần review, không mặc định là lỗi import-time.
- Top-level public duplicate names: danh sách ứng viên kiểm tra, không kết luận trùng chức năng.
- Định nghĩa quá lớn và fan-in/fan-out.

Kết quả trên RC2: 517 module Python, 781 eager import edges, 0 eager import cycle theo bộ phân giải tĩnh; full dependency graph có 6 SCC, trong đó SCC lớn nhất 213 module. Đây là tín hiệu phụ thuộc liên kết mạnh qua lazy imports, không phải bằng chứng 213 module gây lỗi khởi động. Có 85 tên top-level public trùng giữa nhiều module; cần đối chiếu signature, call sites và semantics trước khi hợp nhất.

## Kiểm thử

- `py_compile` cho `main.py` và `main_widgets.py`: đạt.
- Bộ kiểm thử hồi quy chọn lọc bao gồm GUI source contracts, TTS memory/cache, ASR checkpoint/resume, cache lifecycle và recovery: **173 passed, 1 skipped**.
- Test `test_resume_actual_entry_point` được làm độc lập với lượng RAM khả dụng của container bằng cách mock snapshot bộ nhớ ổn định; chính sách sản phẩm vẫn giữ nguyên việc từ chối warm cache khi áp lực RAM cao.
- Full suite: thu thập 9.653 test items, nhưng lần chạy toàn bộ không hoàn tất trong giới hạn thời gian kiểm toán. Không tuyên bố full-suite pass.

## Chưa thực hiện / giới hạn

- Chưa xóa module hoặc helper dựa trên tên trùng; 85 tên trùng là danh sách review.
- Chưa hợp nhất cache/model lease vì chúng có thể sở hữu dữ liệu và vòng đời khác nhau.
- Chưa chuyển 393 phương thức `MainWindow` sang các controller riêng; làm đồng loạt sẽ tạo rủi ro cao cho Qt signal/slot và test source contracts.
- Không thể chạy GUI smoke test, model inference, CUDA/NVENC trên laptop mục tiêu trong môi trường kiểm toán hiện tại. Môi trường kiểm toán là Linux/Python 3.13.5; dự án yêu cầu Python 3.11 và Windows AMD64.

## Chạy lại audit

```powershell
uv run python scripts/audit_architecture.py --source src/vnvoice --out reports/architecture
```

## Chạy kiểm thử hồi quy chọn lọc

```powershell
uv run --extra test pytest -q tests/test_architecture_audit_rc2.py tests/test_asr_stage_resume.py tests/test_rc161_tts_memory.py tests/test_rc600_cache_lifecycle.py tests/test_rc613_incremental_tts.py tests/test_rc795_media_recovery.py
```

## Gợi ý RC3

1. Tách `_video_tab` và workflow video sang `video_workspace_controller.py`.
2. Tách `_video_ai_tab` và recognition orchestration UI.
3. Tách settings/preferences và diagnostics UI.
4. Chuyển source-contract tests sang kiểm tra public API/signal contract thay vì vị trí code.
5. Dùng import-linter/pydeps hoặc resolver chuẩn để kiểm tra chính xác dependency SCC, sau đó mới tháo các cạnh vòng.
6. Chỉ hợp nhất helpers/cache khi có bằng chứng semantics tương đương và benchmark trước/sau.
