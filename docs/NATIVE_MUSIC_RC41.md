# RC41 — Native Music Registry & Studio Controls

## Cập nhật
Giải nén đè RC40, giữ `.venv`, `tools/acestep-native`, `models` và dữ liệu. Không cần tải lại model hoặc cài thêm dependency Python. Chạy `VERIFY_MUSIC.bat`, sau đó `BENCHMARK_MUSIC_NATIVE.bat --duration 15`. Nếu thành công, thử `--duration 30 --song`. Giữ RAM khả dụng tối thiểu 6 GiB (8 GiB khuyến nghị). Không hạ ngưỡng để vượt qua kiểm tra.

## Sửa lỗi thực tế RC40
Log của người dùng ghi nhận cả ba file GGUF nhưng từ chối `synth_model` tên không đuôi. RC41 truyền chuỗi rỗng để engine chọn DiT đầu tiên theo registry; chỉ cho phép bộ GGUF đã biết, kiểm tra SHA256, không tự đổi tên hoặc tải model khác. Nếu có GGUF ngoài bộ thử nghiệm trong thư mục models của ACE-Step native, hãy chuyển chúng sang thư mục khác trước khi chạy. Không tự xóa tệp.
Nguồn cơ chế chọn model: https://github.com/ServeurpersoCom/acestep.cpp/blob/master/docs/ARCHITECTURE.md (giá trị rỗng chọn entry đầu tiên). Binary Windows chưa được chạy trong môi trường kiểm thử của RC41.

## Studio Âm thanh > AI Music
Preset Pop Ballad, Cổ phong, Tiên hiệp, Ambient; BPM 30–240, seed 0–2147483647, bước suy luận thử nghiệm 1–16 (mặc định 8). CLI có `--bpm`, `--seed`, `--steps`. Tiến trình hiển thị trạng thái và RAM lấy mẫu, không giả lập % suy luận. Nút dừng yêu cầu hủy tác vụ đang chạy trong hàng đợi chung, không hủy riêng yêu cầu chưa bắt đầu. Nghe kết quả khi WAV vượt qua kiểm tra; làm mới thư viện tự động sau khi thành công. Không có thêm bản sao WAV.

## Báo cáo
`benchmark.json` ghi chính sách lựa chọn model, danh sách model, SHA256 binary, thời gian, RSS lấy mẫu, RAM khả dụng thấp nhất và RTF nếu thành công. Khi engine trả lỗi, lưu tối đa 8 KiB cuối worker.log và dòng FATAL để dễ chẩn đoán. Không tự thử lại khi chưa biết lỗi; `request.json` ghi tham số thực tế. Xem `docs/NATIVE_MUSIC_RC40.md` cho cài mới và các giới hạn nền tảng; thông số mặc định RC40 vẫn áp dụng trừ lựa chọn model.

## Chưa nghiệm thu
Kiểm thử CLI giả lập chỉ xác nhận request tự chọn model và báo lỗi, không chứng minh registry/binary thực tế hoạt động. Chưa đo hiệu năng, RAM thực, nghe nhạc, phát âm tiếng Việt hoặc Qt Windows. Chưa có % theo bước diffusion, lựa chọn nhiều DiT, tự retry khi registry lỗi, music timeline, stems, portable cold install. Không sửa hay cài đè binary/model đã có. Các tồn đọng cũ vẫn còn.
