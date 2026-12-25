# RC93 – Smart Translation & Compact Workspace

## Nguồn và phạm vi rà soát
- Nền tảng: `VNVoice_18_Startup_Stability_RC92_Source.zip`, SHA-256 `3ad8d54c511107b58555f7079abca36d0ffdace69223143600a963a80890711d`. ZIP gốc kiểm tra CRC thành công. Phiên bản thực RC92 `18.0.6rc92`.
- Đối chiếu nhật ký Windows do người dùng cung cấp: RC92 tạo MainWindow và chạy event loop, đóng có `GUI exit code: 0`. Đây là bằng chứng một lần chạy thành công của RC92, không phải nghiệm thu RC93.
- Rà soát cấu trúc source, launcher/VERIFY hiện có, các đường xử lý Video Editor/Timeline/ASR & Translation, phân vai và bảo toàn metadata khi dịch, lập lô/quota/checkpoint Gemini, import/export và script portable. 161 module Python nguồn, 260 file test ở RC93; kiểm tra cú pháp toàn bộ và chạy toàn bộ pytest. Không tuyên bố đã kiểm toán thủ công mọi dòng hoặc đo mọi pipeline bằng model thật.

## Phát hiện RC92 và xử lý
| Phát hiện | Xử lý RC93 |
|---|---|
| Hai nhóm Phụ đề max width 680px và xếp dọc | Bỏ max width nhóm, dùng hai QGroupBox trong QBoxLayout chuẩn, chuyển hướng khi hẹp; các trường vẫn giới hạn chiều rộng |
| Ô chọn chế độ audio/căn khớp kéo dài | Giới hạn chiều rộng; giữ âm lượng gốc vì khi thiếu thuyết minh render có thể dùng audio nguồn |
| 8192 token đầu vào, 150 câu tối đa mặc định | Lập lô theo giới hạn model đã khám phá, nếu chưa biết dùng ngân sách cục bộ thận trọng 32768 input/16384 output; không cố định 150 ở auto; giới hạn thiết kế 65536 input/32768 output khi metadata cho phép. Các số này là ngân sách phần mềm, không phải quota Google. Full kiểm tra trước; Batch cap 80 câu. Nếu lỗi đầu ra, cả Full và Auto có thể chia để phục hồi |
| countTokens trước từng generateContent | Bỏ cuộc gọi bổ sung; estimate token cục bộ không phải tokenizer chính xác. Quota cục bộ vẫn có hiệu lực |
| ID cục bộ theo lô và JSON sai thứ tự bị từ chối | ID toàn file; sắp xếp theo ID, lưu từng câu hợp lệ, không gửi lại câu đã lưu; loại ID thiếu/trùng/rỗng; khi MAX_TOKENS chỉ lấy object JSON hoàn chỉnh từ prefix, không đoán phần dang dở |
| Quota/timeout, Retry-After | Giữ retry giới hạn, tăng timeout HTTP 180s, hủy khi chờ quota/backoff, dừng khi Retry-After quá 120s; không tự đổi model hoặc API key. Hủy không cắt được socket đang block |
| Không có đường nhập bản dịch Gemini Web có kiểm tra | JSON gắn SHA-256 nội dung/metadata nguồn, ASS/SRT kiểm tra đủ dòng và timecode duy nhất. ASS quy đổi theo centisecond của writer VNVoice; không chấp nhận thay đổi mốc hoặc trùng mốc. ASS/SRT không có digest nguồn, người dùng vẫn phải xác nhận đúng video, đúng ngôn ngữ |
| Dựng lại bảng phụ đề và bảng giọng trên mỗi dòng dịch | Cập nhật trực tiếp ô văn bản khi kiểm tra metadata đạt, không dựng lại bảng vai. Chuyển khóa vai xác nhận, duy nhất; cảnh báo khóa không thể chuyển do trùng. Không ghi đè nếu nguồn/phụ đề đổi trong khi dịch |
| Ngữ cảnh hạn chế | 8 câu trước/sau, bản dịch gần nhất; thêm duration_ms và preset Tiên hiệp/Lồng tiếng. Không khẳng định đúng ngữ nghĩa hay thời lượng TTS |

## Hướng dẫn Gemini Web Bridge
1. Nạp nguyên bản ASS/SRT và chọn ngôn ngữ nguồn/đích, phong cách, prompt.
2. Bấm Xuất file cho Gemini Web. JSON có ID khuyến nghị; ASS phù hợp khi cần thao tác như trước. Prompt được chép clipboard.
3. Mở Gemini Web, tự đính kèm file và dán prompt. Tải file dịch về máy. Không cookie, không tự động gửi qua tài khoản Web.
4. Giữ nguyên phụ đề nguồn trong VNVoice. Nhập bản dịch Web; xác nhận sau khi chương trình kiểm tra ID hoặc timecode. Sai cấu trúc bị từ chối toàn bộ. Kiểm tra ngữ nghĩa sau import.
5. Với API, Tự động là mặc định; Toàn bộ chỉ chạy nếu ước tính phù hợp; Phân lô cap 80 nếu model khó xử lý lô lớn. Khi lỗi, giữ nguyên cues/model/prompt/ngôn ngữ và chạy lại để dùng checkpoint theo ID. Checkpoint RC92 khác cấu trúc, không được nhập tự động. Checkpoint xóa khi dịch thành công. Không lưu API key trong checkpoint. Đầu ra phụ đề có thể chứa dữ liệu riêng tư; lưu cục bộ và chỉ tải lên Google khi đồng ý.

## Kiểm thử
- `VNVOICE_DATA_DIR=<temp> LOCALAPPDATA=<temp> PYTHONPATH=src python -m pytest -q --disable-warnings`: **1498 passed, 6 skipped in 47.54s**; không thất bại. Log: `reports/test_results/RC93_FULL_PYTEST.txt`.
- 14 bài mới trong `tests/test_rc93_smart_translation.py`; cập nhật 2 test cũ để model giả lập trả ID toàn file và nhận tham số cancel, không bỏ điều kiện kiểm chứng.
- AST grammar Python 3.11: 445 file hợp lệ. Runtime kiểm thử Linux/Python 3.13.5, không phải môi trường Windows/Python 3.11 đích.
- Kiểm tra thực tế file ASS người dùng đã gửi: 770 cues, mô phỏng engine trả đảo ID; auto chia 202/215/214/139 câu, estimate input 8658/9118/9067/5896, maxOutputTokens 16384. Đủ 770 câu, metadata giữ nguyên; ghi và nhập lại ASS thành công. Nội dung giả lập không phải bản dịch thật, file của người dùng không được đưa vào ZIP.
- Kiểm tra CRC ZIP, phiên bản pyproject và __init__, tên script portable. Giữ toàn bộ file nguồn và lịch sử RC92.

## Tài liệu tham khảo ngoài nguồn RC92
- Google Gemini troubleshooting: https://ai.google.dev/gemini-api/docs/troubleshooting
- Structured output: https://ai.google.dev/gemini-api/docs/structured-output
- Rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- Giới hạn thực của Google theo dự án/model/tier. Bộ đếm VNVoice theo key/model là công cụ cục bộ, không phải số liệu quota chính thức. Không tự nâng hạn mức.

## Giới hạn / hạng mục tồn đọng
- Môi trường không có PySide6; chưa chạy smoke test MainWindow native RC93. Cần `VERIFY_GUI.bat` trên Windows, mở Phụ đề ở nhiều chiều rộng và DPI. Không khẳng định 1498 bài đạt là chứng nhận giao diện Windows.
- Không có Gemini API key thật, chưa thử request thực tế, không bảo đảm hết 429/400 hoặc nhanh hơn Web. HTTP timeout là socket timeout; không đảm bảo tổng thời gian toàn tác vụ. Hạn mức, tính tương thích model và chất lượng dịch cần kiểm tra thật; không tự động thay cấu hình thinking nếu model báo 400. Full không bắt buộc gửi duy nhất một request trong mọi trường hợp. Web Bridge là thủ công, không tự tải lên/tải xuống.
- Không thay đổi thuật toán model ASR/diarization/TTS/OCR; chưa đo CER/WER/DER/RAM. Chưa hoàn tất hợp nhất giải mã audio, cache xuyên mọi tác vụ, chỉ mục Preview/Timeline, tự động đối chứng toàn bộ nhân vật, tạo lại từng câu TTS lỗi, nhận dạng nhiều vùng OCR, đồng nhất Batch/API và build Portable Offline. Các hạng mục lịch sử giữ tại báo cáo RC92 trở về trước. Không thêm phụ thuộc bắt buộc, không khôi phục HY-MT/OPUS-MT/pyannote.
