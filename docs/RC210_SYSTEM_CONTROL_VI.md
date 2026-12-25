# RC210 – Unified System Control & Stability

Nguồn RC209. Cài đặt là vị trí chung cho Whisper, Sherpa, ONNX ASR, ACE-Step và kiểm tra môi trường. Công cụ/thư viện có danh mục lệnh PowerShell cố định (không tự sửa môi trường Python khi ứng dụng đang chạy); các nút tải model có sẵn vẫn dùng cơ chế cũ. Trên Portable không có script tương ứng thì thông báo dùng ZIP nguồn. Tên model ngắn, trạng thái đủ file không khẳng định inference thành công.

Bốn trang con Tác vụ có vùng cuộn riêng, không cuộn toàn bộ tab. Ẩn waveform khi cửa sổ dưới 720 px logic; nút phát/dừng, seek và tiến độ được giữ. Chi tiết tài nguyên trong tooltip. Worker RSS không hiển thị mẫu bằng 0, dùng MiB. Giữ phần trăm khi TTS tạm dừng do thiếu RAM. Không thay đổi ngưỡng 768 MiB/2 GiB và cơ chế bảo vệ chung. CPU budget là giá trị lúc tính, không phải đo số luồng native đang chạy. Không tự phục hồi worker mới trong bản này.

Khôi phục WA_QuitOnClose=False cho hộp thoại video toàn màn hình. Cập nhật kiểm thử cấu trúc giao diện cũ và công cụ smoke DPI theo thiết kế mới. Cần chạy VERIFY_WORKSPACE.bat và VERIFY_DPI.bat trên Windows 11; môi trường Linux hiện không có PySide6. Không đo model thật hoặc RAM vật lý; không chứng nhận Stable. Chưa xử lý toàn bộ backlog RC202–209, unified cache quota, tài nguyên xuyên tiến trình, tái cấu trúc nhiều câu và xác minh danh tính người nói. Không khẳng định đã sửa triệt để cắt giao diện trước khi thử Windows.

Kiểm thử: lượt full đầu 2163 passed, 6 failed, 6 skipped. RC209 baseline sáu test đó: 4 failed, 2 passed. Sau sửa, nhóm 49 test đạt; full chưa chạy lại trên trạng thái cuối. Xem reports/RC210_*.
