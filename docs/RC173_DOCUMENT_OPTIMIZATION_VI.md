# RC173 – Document Production Optimization

- Tab Sách & Tài liệu: tùy chọn Chia đoạn thích ứng nội dung (thử nghiệm), mặc định tắt. Giới hạn cục bộ giảm còn 75% khi chữ Hán >=35% hoặc mật độ dấu ngắt >=4,5% (ít nhất 4 dấu). Vẫn ưu tiên ranh giới câu/đoạn. Không tự dịch hay sửa nội dung; không thay đổi kế hoạch theo RAM. Bật tùy chọn sẽ tạo namespace checkpoint riêng. Inspector, phát audio checkpoint, xuất chương và TTS văn bản hiển thị cùng dùng chính sách này.
- Content cache: sao chép và SHA-256 trong một lượt đọc theo khối 1 MiB, kiểm tra hủy giữa các khối, vẫn kiểm tra tín hiệu/định dạng theo chính sách cũ và thay thế nguyên tử. Không đổi khóa cache RC169. Không tự xóa cache hoặc hard-link WAV.
- Tự phục hồi worker: cho phép bản sửa khi có dấu vân tay file bản sửa (tối đa 4 MB), nguồn và thông tin mẫu giọng không đổi; kiểm tra lại trước khi khởi động lại. Giữ tối đa một lần phục hồi và không tự lặp yêu cầu ép tạo lại đoạn. Nếu không thể xác minh, dừng an toàn.
- Ước tính thời gian: trung vị tối đa 7 khoảng giữa các đoạn hoàn thành, cần ít nhất 3 mẫu ổn định. Không hiển thị khi quá nhanh hoặc dao động mạnh, khi kiểm chứng hoặc khi chuyển chương. Chỉ là dự báo nhịp hiện tại, chưa gồm ghép/kiểm chứng; có thể sai khi các đoạn sau khác độ dài hoặc cache hit thay đổi.

## Sử dụng
Để giữ checkpoint cũ: không bật chia đoạn thích ứng; giữ các thông số cũ. Để thử nghiệm chia đoạn mới: bật tùy chọn và xem các đoạn của chương trước khi xuất. Bản sửa JSON cũ có thể không khớp kế hoạch mới, cần tạo lại bản sửa từ Inspector. Tự phục hồi cần bật worker riêng và tự tiếp tục khi RAM phục hồi.

## Tồn đọng
Chưa benchmark VieNeu thật, chưa có dự đoán thời lượng audio theo văn bản, chưa tối ưu khử trùng lặp vật lý, chưa có audiobook timeline, chưa nghiệm thu PDF đa cột, GUI Windows hoặc Portable Offline. Không thay đổi mặc định Batch ASR, Foreground OCR hay cache xuyên tài liệu. Proxy Video Editing và Unified Runtime vẫn trong lộ trình.
