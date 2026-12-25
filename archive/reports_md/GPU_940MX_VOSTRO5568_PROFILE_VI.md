# Cấu hình VNVoice cho Dell Vostro 5568 – i7-7500U / RAM 8 GB / GeForce 940MX DDR3 4 GB

## Mục tiêu
Ưu tiên độ ổn định và không làm đầy RAM/VRAM. 940MX là GPU Maxwell đời cũ; việc có DirectX 12 không chứng minh CUDA hoặc NVENC hoạt động. Cần kiểm tra trên máy thật bằng `DIAGNOSE_940MX.bat`.

## Cách chạy
- Chạy `RUN_940MX.bat` để mở VNVoice với giới hạn luồng thư viện native ở mức 2.
- ASR đặt `VNVOICE_ASR_DEVICE=auto`: CTranslate2 tự dùng CUDA nếu thiết bị và runtime tương thích; nếu không, dự án có đường CPU fallback. Không ép `cuda` trước khi chẩn đoán.
- OCR đặt CPU (`VNVOICE_OCR_DEVICE=cpu`) vì pipeline OCR hiện tại của dự án dựa trên Tesseract; biến chọn CUDA không tự biến Tesseract thành OCR CUDA.
- TTS giữ CPU theo thiết kế để dành VRAM cho ASR và giao diện.
- Video: pipeline hiện có các đường encoder phần cứng/CPU ở những luồng phù hợp, nhưng chỉ chọn NVENC khi FFmpeg kiểm tra encode thử thành công. Không mặc định NVENC có mặt chỉ vì máy có GPU NVIDIA.

## Quy tắc sử dụng
1. Không chạy ASR, TTS, OCR hàng loạt và render video đồng thời.
2. Với RAM 8 GB: đóng trình duyệt nhiều tab và ứng dụng nặng trước khi nạp model; ưu tiên xử lý từng công đoạn.
3. Nếu ASR CUDA báo lỗi khởi tạo hoặc chậm hơn CPU, chạy `RUN.bat` bình thường (CPU path) hoặc đặt `VNVOICE_ASR_DEVICE=cpu` trong launcher.
4. Không cài CUDA Toolkit/cuDNN tùy tiện. Bản CTranslate2/ONNX Runtime phải khớp driver và runtime mà wheel đóng gói yêu cầu.
5. Để cải thiện tổng thể rõ rệt, nâng RAM lên 16 GB (nếu máy hỗ trợ) và dùng SSD nếu hiện tại còn HDD thường có lợi hơn cố ép mọi model lên 940MX.

## Kiểm tra sau khi cài
Chạy `DIAGNOSE_940MX.bat`, lưu toàn bộ kết quả JSON. Đồng thời kiểm tra Task Manager > Performance khi chạy ASR/video để xem GPU engine nào thực sự hoạt động và Dedicated GPU memory.

## Giới hạn
Không thể xác nhận hiệu năng thực tế, NVENC, CUDA compute capability hay độ ổn định nhiệt từ ảnh DirectX Diagnostic Tool. Cần báo cáo chẩn đoán trên máy thật và benchmark cùng một tệp đầu vào để so sánh.
