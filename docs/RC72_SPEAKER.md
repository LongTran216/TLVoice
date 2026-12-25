# Hướng dẫn RC72

Cài model Sherpa và bộ phân loại giọng bằng INSTALL_MODELS.bat / INSTALL_VOICE_CLASSIFIER.bat. Chọn số người nói thực tế nếu biết; không nhập 2 chỉ vì muốn hai nhóm giọng Nam/Nữ. Phân vai toàn video mới dùng Sherpa rồi ONNX và đối chiếu nhiều câu. Các nút phân tích lại câu chọn/chưa rõ vẫn dùng ONNX độc lập, không phải xác minh toàn video.

Sherpa mặc định đã dùng ERes2Net theo installer. Nếu có model trích xuất embedding Sherpa-ONNX tương thích 16 kHz (ví dụ CAM++), có thể đặt tên embedding_verify.onnx trong thư mục model Sherpa đang chọn. Chỉ bật đối chứng này ở chế độ tự động số người nói, 2–24 cụm và đủ mẫu sạch. Không dùng bản sao model chính để giả làm đối chứng độc lập. Model tùy chọn không được tự tải, chưa kiểm thử inference trong môi trường phát hành. Nếu không tương thích hãy chuyển file ra khỏi thư mục. Ngưỡng cosine 0.88 là heuristic chưa hiệu chuẩn.

Hồ sơ chất giọng: ít nhất 3 câu không trùng nhau, tổng khung thời gian 3 giây, từng câu VAD >= 800 ms, điểm ONNX >= .85 và hỗ trợ thời gian >= .65. Mẫu có cảnh báo VAD không dùng. Nhãn mâu thuẫn mạnh trong cụm => chưa xác định; chỉ bổ sung nhãn chưa rõ nếu có hỗ trợ thời gian >= .75 và VAD đủ. Không sửa timecode, không ghi đè khóa thủ công GUI. Không phải xác suất chính xác.
