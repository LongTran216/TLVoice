# RC1072 Dynamic OCR
Tái sử dụng kết luận pixel giống hệt từ kiểm tra uniform_light_shift thay vì so sánh toàn ảnh lần thứ hai. Không thay đổi ngưỡng, lịch anchor, kết quả OCR hoặc timecode. Kiểm thử giả lập 3 frame: 1 lần OCR, 1 thay vì 2 lần array_equal trên frame trùng. 27 test đạt trên Linux; chưa benchmark model thật hoặc Windows.
