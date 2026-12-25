# VNVoice RC1093 – Slideshow Manifest Integrity & Timecode Guard

## Vai trò PO/PM – BA
- Giữ nguyên nghiệp vụ RC1092: ảnh tĩnh hoặc slideshow JSON là nguồn hình tùy chọn trong workflow ghép video/âm thanh; narration vẫn là trục thời lượng.
- Chuẩn hóa hai dạng timeline được hỗ trợ: `start/end` liên tục hoặc `duration` tuần tự. Không cho phép trộn hai dạng trong cùng manifest.
- Không thay đổi cấu trúc manifest hợp lệ hiện có, giới hạn 2–40 ảnh, quy tắc khớp thời lượng narration (sai số tối đa 0,75 giây), transition hoặc chất lượng encode.

## UX/UI
- Giữ nguyên luồng thao tác RC1092 và các công cụ tạo manifest / Auto-Chapter Sync / xem timeline.
- Lỗi manifest hiện được phát hiện sớm, thông báo rõ mục ảnh hoặc loại timecode sai, thay vì đẩy lỗi xuống FFmpeg.
- Không thêm màn hình/cài đặt mới không cần thiết cho việc sửa tính toàn vẹn dữ liệu.

## Software Architect – Tech Lead
- `slideshow_engine.load_slideshow_manifest`: giới hạn manifest 2 MiB; từ chối hằng số JSON không hữu hạn (`NaN`, `Infinity`), boolean giả dạng số, thời lượng/timecode không hữu hạn.
- Bắt buộc định dạng ảnh nằm trong tập suffix hỗ trợ; kiểm tra manifest không trộn `duration` với `start/end`.
- Siết continuity từ 50 ms xuống 2 ms; ngăn khe hở/chồng lấn timecode có thể tạo lệch hình so với narration.
- `video_mixer.render_mixed_video`: kiểm tra narration trước khi probe duration để trả lỗi nghiệp vụ chính xác nếu thiếu track lời đọc.
- Phiên bản package: `18.0.270rc1093`.

## QA – Kết quả kiểm thử
- `compileall src` và test mới: PASS.
- Nhóm hồi quy slideshow/video mixer + Adaptive TTS 8GB + video workspace + source timeline + TTS idle handoff: **49 passed**.
- Có kiểm thử FFmpeg thực trong `tests/test_video_mixer.py` (nếu FFmpeg/ffprobe khả dụng trong môi trường).
- Môi trường thực thi hiện tại là Python 3.13.5; dự án khai báo Python `>=3.11,<3.12`. Vì vậy kết quả này không thay thế xác minh trên runtime Python 3.11/Windows.
- Chưa xác minh GUI Windows, Portable Offline, cold/warm TTS trên Dell Vostro 5568 / RAM 8 GB / GeForce 940MX; chưa chạy toàn bộ test suite.

## Cổng phát hành
RC1093 là gói mã nguồn đã sửa và kiểm thử có mục tiêu, không phải chứng nhận phát hành production. Trước phát hành cần chạy `VERIFY_RC1093.bat` trong môi trường Python 3.11 Windows, full test suite, kiểm thử GUI workflow tạo slideshow và benchmark TTS trên máy đích.
