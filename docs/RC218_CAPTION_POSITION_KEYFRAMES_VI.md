# RC218 – Caption Position Keyframes

- Hai preset mới Rise Reveal và Side Glide trong danh sách Chuyển động; dùng vị trí X/Y đã có của từng câu làm đích. Nội suy tuyến tính trong cửa sổ xuất hiện tối đa 420 ms. Độ dịch chuyển tối đa 48 đơn vị Y hoặc 80 đơn vị X trong hệ tọa độ ASS 1920×1080, tỷ lệ theo cường độ. Câu dưới 300 ms hoặc cường độ 0 không chuyển động.
- Qt dùng position_at; ASS dùng move thay vì pos. Nhập lại ASS move với tọa độ nguyên không âm lấy vị trí đích; không khôi phục đường chuyển động tùy ý. Giữ một Dialogue cho mỗi câu.
- Sửa alpha của bóng chữ bị ghi đè bởi alpha chuyển động: nội suy từ độ trong suốt ban đầu đến alpha gốc của kiểu bóng (0x30 với bề mặt màu, 0x80 mặc định).
- Không thêm dependency, không nạp model. Không thay đổi nội dung, timecode, engine nhận dạng/TTS, ngưỡng RAM.
- Kiểm thử Linux: 108 đạt, gồm render FFmpeg/libass thực tế với hai preset, so khung hình sau chuyển động với kiểu tĩnh, hồi quy vị trí, kiểu chữ, quản lý model. Lượt đầu 106 đạt, 2 lỗi alpha bóng; đã sửa và chạy lại.
- Giới hạn: chưa kiểm thử GUI Windows/Qt, chưa chạy toàn suite, chưa có trình chỉnh keyframe tùy ý, tracking khuôn mặt, hiệu ứng riêng từng câu, Smart Word Focus hay Dynamic Gradient. Preset chuyển động vẫn áp dụng chung. Giới hạn tọa độ tâm không đảm bảo toàn bộ chữ luôn trong khung khi vị trí thủ công sát biên; Preview có thể clamp khác libass. Nhập ASS không giữ đầy đủ kiểu chữ/chuyển động. Chưa benchmark CPU.
- Tồn đọng: tự phục hồi RAM, quota cache toàn hệ thống, quản lý mọi model, ánh xạ người nói, CTC, nghiệm thu Portable.
