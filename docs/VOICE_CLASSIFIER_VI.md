# Phân vai Nam/Nữ — bản phát triển RC7

Chạy INSTALL_VOICE_CLASSIFIER.bat một lần sau khi giải nén. Cần Internet để cài phụ thuộc và tải model; sau đó suy luận offline. Có thể dùng biến VNVOICE_VOICE_CLASSIFIER để trỏ tới đúng file model đã kiểm tra SHA-256. Không tắt SSL. Nếu tải thất bại, chạy lại; file .part được dùng để tiếp tục tải. Không dùng kết quả mô phỏng làm kết quả thực.

Chọn Video & Lồng tiếng → Chỉ nhóm giọng Nam/Nữ → Phân vai. Chế độ này bỏ qua Sherpa và số người nói. Chế độ kết hợp chạy Sherpa rồi phân loại mỗi câu bằng ONNX; không tự gán TTS trước khi kiểm tra nhãn. Chế độ từng người nói không đổi. Chấm điểm từng cửa sổ; không chắc chắn hoặc không đồng thuận thì giữ Chưa xác định. Không phải xác định giới tính thật. Cần kiểm tra thủ công. Kết quả mới không tự ghi nếu nội dung/timecode/nhãn thay đổi trong lúc chạy ONNX. Gating theo năng lượng chưa phải VAD, chưa loại được nhạc nền.

Model: https://huggingface.co/Alice-Sabrina-Ivy/voice-gender-classifier-onnx-q8 — ECAPA-TDNN quantized, MIT; original https://huggingface.co/JaesungHuh/voice-gender-classifier. Model chưa được tải tại môi trường kiểm thử do DNS không truy cập được; không kèm trọng số. SHA256 được lấy từ trang file model. Chưa đo chính xác trên tiếng Trung hoặc video người dùng, chưa nghiệm thu Windows. Cần nhãn đối chứng và kiểm thử thật. Mục tiêu 95% chưa được xác nhận.
