# RC598 – TTS Core Performance & Natural Dubbing

## Kiểm tra SDK thực tế

VNVoice khóa `vieneu==3.8.5`. Nguồn đối chiếu: https://github.com/pnnbao97/VieNeu-TTS/blob/v3.8.5/src/vieneu/v3turbo.py (các hàm `_enroll_reference`, `encode_reference`, `_resolve_ref`, `infer_batch`, constructor).

- Turbo ONNX chọn FP32 theo mặc định SDK; VNVoice chưa yêu cầu INT8. Chưa xác minh file trọng số thực sự được map trên máy Windows của người dùng.
- SDK đã có cache đặc trưng theo nội dung mẫu. Không xây dựng lại cơ chế mã hóa; thử nghiệm ở adapter chỉ tránh đọc và băm lại file trên các lượt dùng cùng mẫu có metadata không đổi. Đây không phải giảm từ N lượt mã hóa native xuống một lượt trong SDK thực, vì SDK cũ đã có cache.
- `infer_batch` CPU vẫn tuần tự. Không bật batch hay nhiều model song song. INT8/Nano chưa tích hợp hoặc benchmark.

## Benchmark trên máy Windows

Chạy tại thư mục VNVoice, với môi trường và model đã được cài:

```powershell
.\BENCHMARK_TTS.bat --repeats 5 --warmup --thread-sweep
.\BENCHMARK_TTS.bat --repeats 5 --warmup --threads 4 --reference "D:\Voice\sample.wav" --compare-reference
```

`--threads` là trần CPU, không bảo đảm dùng đúng số luồng đó. Xem `actual_threads`. Đổi đường dẫn mẫu theo file thực tế. Có thể dùng `--voice "Tên preset"` cho giọng preset. Nếu cần lưu JSON thuần, lưu stdout vào tệp; log SDK có thể xen vào stdout tùy phiên bản, nên kiểm tra kết quả trước khi phân tích tự động. Các WAV benchmark là file tạm, không sửa thư viện giọng hay output dự án. Không chạy đồng thời với tác vụ khác. Nếu thiếu model, SDK có thể yêu cầu tải tài nguyên như trước. RTF warm gồm chi phí suy luận, lưu WAV và điều phối; lượt đầu mã hóa mẫu có thể nằm trong nhóm warm khi chỉ khởi động preset. RTF aggregate bao gồm các lượt đo, không gồm warmup preset. Đối chứng tuần tự chịu ảnh hưởng nhiệt độ, hệ điều hành và sampling ngẫu nhiên; không tự chọn cấu hình nhanh nhất.

## Thử nghiệm đặc trưng mẫu

Mặc định tắt. Đường benchmark `--compare-reference` tự chạy baseline rồi tuyến thử nghiệm. Nếu kết quả trên máy thật và chất lượng được kiểm chứng, có thể thử toàn bộ tác vụ trong một phiên riêng:

```powershell
$env:VNVOICE_TTS_REF_REUSE = '1'
uv run --link-mode=copy vnvoice
# Sau khi thoát ứng dụng:
Remove-Item Env:VNVOICE_TTS_REF_REUSE -ErrorAction SilentlyContinue
```

Không bật trong dự án đang nghiệm thu chất lượng nếu chưa nghe đối chứng. Dùng nội dung mới khi thử để tránh checkpoint có sẵn làm sai benchmark. Chỉ áp dụng đúng SDK 3.8.5, lớp V3TurboVieNeuTTS, ONNX. Nếu SDK không hỗ trợ, giữ `ref_audio` như cũ. Tối đa 16 bản ghi x 512 KiB; copy mảng khi truyền SDK, tránh sửa cache ngoài ý muốn. Metadata file gồm đường dẫn, kích thước, mtime, ctime, dev/inode; không băm lại nội dung trên mỗi cache hit, nên không phải bằng chứng tuyệt đối nếu file bị sửa mà metadata được giữ nguyên. Các cơ chế kiểm tra dữ liệu hiện hữu ở tầng lồng tiếng/đọc truyện vẫn giữ nguyên. Giải phóng cache khi giải phóng SDK.

## Giọng tự nhiên

Mặc định mới của combobox GUI là `natural_no_overlap`; các chế độ cũ, API, preset và cấu hình rõ ràng vẫn được giữ nguyên. Không thay timecode phụ đề. Câu sau có thể bị dời so với hình, không tự tăng tốc để vừa slot hoặc tự cắt lời. Nếu tổng lịch nói vượt cuối video, từ chối xuất và bảo toàn output cũ. Dùng tác vụ đo TTS để xem xung đột trước khi xuất. Đây là lựa chọn chất lượng, không bảo đảm mọi video đều xuất được.

## Kiểm thử

233 test chọn lọc đạt. Kiểm thử mới dùng model giả lập và WAV thực để kiểm tra cache hit, bất biến nguồn, lỗi nguồn, giới hạn LRU, hủy model, fallback, benchmark và tránh tạo lại cụm câu khi giữ giọng tự nhiên. Chưa có GPU (không cần), Windows/PySide6, model VieNeu thực, đo peak RAM, CER/WER hay nghe đối chứng. Chưa hợp nhất cache audio toàn bộ tác vụ, chưa thay phân đoạn, chưa nâng cấp kiểm chứng chất lượng hoặc hoàn tất phạm vi RC599–RC602.
