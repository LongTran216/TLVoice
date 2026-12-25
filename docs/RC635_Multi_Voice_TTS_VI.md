# RC635 – Multi-Voice TTS Diagnostics

Benchmark hỗ trợ `--references` (tối đa 16 mẫu khác nhau), luân phiên từng giọng trên cùng bộ văn bản và báo lượt chạy, encode, cache hit theo mẫu. Đối chứng kiểm tra ranh giới ca văn bản/giọng/luồng CPU và thay đổi metadata của mẫu. Báo cáo lồng tiếng bổ sung `selected_voice_count` và `voice_work` (tên giọng, yêu cầu service thành công, lượt cache audio chung và thời gian service); không tính các lượt tái sử dụng checkpoint trước service vào requests. Không thêm model, thư viện hay tùy chọn GUI. Chính sách cache và engine không đổi.

Đo trên máy đích: `uv run python -m vnvoice.tts_benchmark --warmup --suite --threads 4 --compare-reference --references "D:/voice/a.wav" "D:/voice/b.wav"`. Trong SDK giả lập: 6 lượt với 2 mẫu, adapter thử nghiệm encode 2 lần, hit 4 lần. Không chứng minh giảm encode của SDK thật ở đường dẫn mặc định hay cải thiện RTF/chất lượng giọng. 397 kiểm thử chọn lọc đạt trong 18,13 giây. Chưa chạy model thật, GUI Windows 11 hoặc hồi quy toàn hệ thống. Không tự bật cache hay INT8. Xem reports/rc635_selected_tests.log.

