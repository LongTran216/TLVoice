# RC364 – Tách giọng hát offline (thử nghiệm)

## Cài đặt tùy chọn

1. Đóng VNVoice. Giải nén RC364 đè lên thư mục nguồn hiện có, giữ nguyên `.venv` và model.
2. Chỉ khi cần tách giọng: chạy `INSTALL_VOCAL.bat`. Lần cài đầu cần Internet. Script tạo `tools/vocal_env` riêng, cài Demucs 4.0.1 với PyTorch/torchaudio CPU 2.5.1, tải checkpoint htdemucs chính thức và kiểm tra tiền tố SHA-256 của checkpoint. Không thay đổi môi trường VNVoice chính. Nguồn model: https://github.com/facebookresearch/demucs và https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th . Chỉ dùng checkpoint tin cậy.
3. Kiểm tra bằng PowerShell: `.\VERIFY_VOCAL.bat "D:\Videos\short-song.mp4"`. Chọn đoạn có lời hát ngắn; lệnh thực hiện tách thật và kiểm tra PCM, không đo chất lượng nhận dạng.
4. Mở VNVoice, Nhận dạng → Loại nội dung → Ca nhạc / Lời bài hát hoặc Hội thoại + Ca nhạc; bật **Tự động tách giọng hát · Demucs CPU (thử nghiệm)**. Bật checkpoint để lưu và tái sử dụng vocal. Không chọn thêm file vocal khi bật tùy chọn tự động. Nếu chưa cài hoặc thiếu model, nhận dạng sẽ báo lỗi rõ ràng, không tự tải, không tự chuyển sang âm thanh gốc.
5. Chọn model Whisper đã cài, ngôn ngữ nguồn, bắt đầu nhận dạng. Các bước phục hồi vùng nghi thiếu vẫn đọc âm thanh gốc để tạo đề xuất độc lập; nghe kiểm tra trước khi chèn. Không có đối chứng tự động từng câu giữa vocal và bản gốc.

## Giới hạn

- Demucs chạy CPU trong subprocess, `--repo` cục bộ, một job, shifts=0. FFmpeg chuẩn bị stereo 44,1 kHz với mốc 0; vocal được chuyển về mono PCM 16 kHz. Chỉ sửa sai số lấy mẫu tối đa 16 mẫu ở cuối, từ chối sai lệch lớn hơn; điều này không chứng minh căn chỉnh âm vị chính xác. Không thay đổi âm thanh của video gốc.
- Cache theo nội dung nguồn/PCM, danh tính model, Python và FFmpeg; ZIP riêng có checksum, tối đa 8 mục và 512 MiB (best effort), bỏ qua cache quá 256 MiB/mục. Model hoặc nguồn thay đổi thì xử lý lại. Không hỗ trợ cache vocal khi tắt checkpoint.
- Giới hạn RAM ước lượng 3 GiB + 2 MiB/giây xấp xỉ; không phải benchmark đỉnh RAM. Nếu không đọc được telemetry, vẫn thử xử lý. Với video dài, có thể tốn RAM và thời gian lớn; ưu tiên clip ngắn. Demucs có thể làm mất âm tiết hoặc tạo artefact; dùng vocal tách sẵn hoặc nguồn gốc nếu cần.
- Tiến độ đọc phần trăm từ log khi Demucs cung cấp; nếu không có, chỉ báo giai đoạn. Dừng tác vụ kết thúc tiến trình Demucs chính. Chưa nghiệm thu cây tiến trình trên Windows.
- Chưa có checkpoint chia nhỏ trong chính quá trình tách; hủy giữa chừng phải tách lại. Cache chỉ lưu đầu ra hoàn chỉnh.
- Chưa kiểm thử bộ cài PowerShell, GUI Qt, model thật, CER/WER, tốc độ trên máy Windows 11 và Portable Offline. Môi trường thử nghiệm có Demucs 4.0.1 nhưng thiếu trọng số htdemucs; DNS kho tải model không truy cập được. Bản nguồn không kèm model hoặc môi trường Python riêng.
