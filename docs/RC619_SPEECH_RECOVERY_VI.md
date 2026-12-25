# RC619 – Speech Recovery Evidence
- Kiểm chứng chọn lọc: cảnh báo chỉ có long_edge_pause không kích hoạt ASR mới; nếu có báo cáo toàn văn thì dùng lại. Khoảng nghỉ giữa đoạn hoặc thời lượng bất thường vẫn được kiểm chứng. Không tự cắt audio. Cảnh báo vẫn tồn tại; không chứng minh nội dung đúng. Có thể bỏ sót lỗi nội dung nếu chỉ bật chọn lọc.
- Phục hồi TTS và lồng tiếng: từ chối báo cáo có expected không khớp văn bản; báo cáo cũ thiếu trường expected vẫn tương thích. Không đổi giới hạn 20 lượt hoặc thuật toán suy luận.
- FP32 mặc định, INT8 và cache thử nghiệm không thay đổi. Không cần model mới.
- Kiểm thử chọn lọc RC598–RC619: 149 đạt (xem reports/rc619_selected_tests.log). Chưa chạy model thật, Windows GUI hay toàn bộ suite. Ngưỡng khoảng nghỉ RC618 giữ nguyên, chưa hiệu chỉnh thực tế.
