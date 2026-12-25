# RC639 – Shared Whisper Review Lease

- Dùng lại cache model Whisper CPU/int8 hiện có, không thêm model hay cache native thứ hai. Chỉ khi review sở hữu scope ngoài và danh tính factory/model/luồng CPU khớp. Với scope lồng, giữ cách sở hữu private cũ.
- Giữ chính sách RAM và TTL của region_model_cache: eco hoặc RAM khả dụng dưới 5 GiB không giữ lease; khi chuyển sang TTS, scope ngoài giải phóng lease trước khi tải engine. Không giữ lease khi hủy hoặc lỗi kiểm chứng. Chặn nạp engine lồng trong scope kiểm chứng TTS ngoài.
- Kiểm tra văn bản tham chiếu và sự tồn tại file cho toàn bộ batch trước khi xin model. Vẫn kiểm tra trạng thái file ở từng bước như RC638. Thêm chỉ số model_reused vào báo cáo (False nếu không có lần nạp/tái sử dụng).
- Không thay đổi thiết lập nhận dạng, phát âm, timecode, cache transcript, INT8 của VieNeu hay tùy chọn thử nghiệm.

Đối chứng SDK giả lập: hai lượt review riêng, cùng model và RAM khả dụng 9 GiB: 1 lần nạp, 2 lần ASR; với 3 GiB khả dụng: 2 lần nạp. Chuyển sang TTS làm mất lease Whisper. Không phải benchmark tốc độ hay RAM native. Chưa kiểm thử VieNeu/Whisper thật, GUI Windows 11, toàn bộ hệ thống. Giữ cache native chỉ trong tiến trình, không có đảm bảo bộ nhớ hệ điều hành được thu hồi tức thời. Quy tắc cache dựa trên metadata của model, không phải khóa file nguyên tử. Workflow xen kẽ TTS–ASR–TTS vẫn cần chuyển model theo chính sách an toàn.
