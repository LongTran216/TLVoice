# RC562 – Runtime & Casting Consolidation (ứng viên mã nguồn)

## Mục tiêu
Tiếp tục RC561, không tăng số model hoặc dependency, không bật thêm AI thử nghiệm. Sửa vòng đời TTS, giảm thao tác GUI và ghi hồ sơ lặp. Giữ API, giọng đã chọn, khóa vai và cơ chế checkpoint hiện có.

## Thay đổi mã nguồn
1. `tts_idle.release`: giải phóng theo quyền sở hữu SDK `_tts`, không phụ thuộc thuộc tính `ready` ở engine cũ. Không lỗi khi engine chưa đăng ký weakref; SDK chỉ đóng một lần, xóa nhận dạng model/luồng khi giải phóng.
2. `_video_auto_bind_pro`: chặn tín hiệu mỗi combobox khi gán theo lô, khôi phục trạng thái tín hiệu trong `finally`. Cập nhật tổng hợp một lần, lưu hồ sơ một lần khi đã có profile; trường hợp chưa có profile vẫn lưu rõ ràng.
3. `_video_refresh_speaker_voices`: chỉ dựng lại widget khi danh sách vai hoặc danh sách giọng thay đổi, hay bảng thực tế không khớp; cập nhật lựa chọn có chặn tín hiệu. Ưu tiên lựa chọn đã lưu, giữ lựa chọn trống rõ ràng, giọng không còn trong thư viện quay về mặc định như trước. Giữ lựa chọn hàng đang hiển thị.
4. `_video_filter_speaker_bindings`: đọc từ khóa và bộ lọc một lần, không đặt lại trạng thái hiển thị hàng nếu không thay đổi.
5. Bỏ lượt lưu hồ sơ trùng sau sự kiện sửa nhãn người nói (hàm refresh đã lưu khi có profile).

## Đối chứng số thao tác
Trích chính hàm `_video_auto_bind_pro` từ ZIP RC561 và mã RC562; chạy với lớp mô phỏng combobox phát callback khi đổi giá trị, mock DB và kết quả auto_bind. Mỗi lượt save mô phỏng một lượt persist nếu có profile. Tất cả vai đổi giọng, có profile. Không chạy Qt hoặc AI thật.

| Số vai | RC561 cập nhật / lưu | RC562 cập nhật / lưu |
|---:|---:|---:|
| 10 | 11 / 12 | 1 / 1 |
| 100 | 101 / 102 | 1 / 1 |
| 500 | 501 / 502 | 1 / 1 |

Chỉ đo số lời gọi, không suy diễn tỷ lệ tăng tốc suy luận hoặc FPS. Trong trường hợp kho giọng và tập vai ổn định, số combobox tạo lại giảm từ N xuống 0; không khẳng định thời gian thực tế.

## Giải quyết 7 lỗi tái hiện từ RC561
- `test_rc137_resource_director`: lỗi mã thật ở engine cũ không có `ready`; sửa mã, giữ test. Bổ sung kiểm thử đóng SDK đúng một lần với engine không weakrefable.
- `test_dubbing_refit_next`: từ RC506 PCM tương thích được di chuyển thẳng, bỏ FFmpeg unity-tempo. Fixture cũ mô phỏng sai lượt overshoot. Sửa fixture để overshoot đúng lượt fit đầu, xác nhận retry tăng tốc không vượt 1.3x và độ dài mẫu đúng.
- `test_rc176_unified_runtime`: RC438 cho phép thu hồi TTS idle **trước** khi nhận tác vụ generic. Test giữ model đang dùng chuyển sang scope TTS; các test RC438 vẫn kiểm chứng thu hồi lúc admission và bảo vệ TTS đang chạy.
- `test_rc195_compact_guidance`: `maintenance_note` cũ đã được thay bởi `copy_setup` trong cụm công cụ cài đặt; kiểm tooltip trên phần tử hiện hữu, không thêm lại nhãn thừa.
- `test_rc199_release_hardening`: schema 4 hiện hành bổ sung fingerprint và kiểm tra hệ đích. Kiểm schema 4 và các probe bổ sung, giữ điều kiện cách ly profile/không tự chứng nhận.
- `test_rc207_unified_cast`: thao tác duyệt vai đổi từ tuple sang nút `approve_btn` trong workspace RC544; giữ tiêu chí một route duy nhất, không khôi phục nút cũ.
- `test_rc304_subject`: AI thử nghiệm được đưa lại theo hướng RC466; kiểm opt-in mặc định tắt, advanced ẩn, dịch vụ thủ công chưa được kích hoạt nếu chưa xác minh. Không xóa test hoặc vô hiệu hóa AI hiện có.

## Giới hạn nghiệm thu
Môi trường kiểm thử Linux/Python 3.13, thiếu PySide6 và model đầy đủ; không phải Windows 11/Python 3.11. Không có đo inference thực tế ASR, OCR, Sherpa, TTS; chưa đo DPI, preview/timeline, RAM hay hiệu quả đầu ra thật. Không thêm model/dependency. Đây là ZIP mã nguồn, không phải portable offline chứa model. Chưa nghiệm thu toàn bộ ứng dụng. Xem reports/RC562_TESTS.txt cho kết quả kiểm thử hiện có.

## Kiểm tra tại Windows
Giải nén sang thư mục riêng, chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat. Kiểm tra tự gán giọng, chọn thủ công, thay đổi vai, xóa/thêm giọng thư viện, mở dự án khác, lọc và chọn vai, giữ các nhãn đã khóa. Kiểm thử TTS và ASR bằng model hiện có. Không xóa dữ liệu/model cũ.
