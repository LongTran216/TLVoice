# RC634 – TTS Performance & Quality Audit

Kiểm tra văn bản trước khi xin tài nguyên TTS: đầu vào rỗng/sai kiểu không giải phóng SDK đang nạp, không phát sinh admission. Lỗi native vẫn giải phóng SDK như trước. Đối chứng ASR bỏ tham chiếu model trước khi nhả khóa model (không bảo đảm native giải phóng toàn bộ RAM nếu còn tham chiếu khác). Benchmark tách lượt cold/warm; không có warm thì median_warm_rtf là null. Đối chứng cache tham chiếu chỉ báo chênh lệch warm RTF khi SDK hỗ trợ và tập lượt warm, ca văn bản, số luồng tương ứng khớp; không tự bật thử nghiệm. Không thêm model, phụ thuộc hoặc tùy chọn GUI.

Hồi quy chọn lọc: 415 đạt trong 18,29 giây, gồm 10 ca mới. Trong kiểm thử SDK giả lập, sau đầu vào lỗi vẫn sử dụng model cũ (1 lần nạp thay vì 2 theo hành vi trước). Chưa đo RTF/RAM bằng VieNeu/Whisper thật, chưa nghiệm thu Windows 11 hay toàn bộ test. Không thay đổi chính sách CPU/RAM hoặc ngưỡng chất lượng; cache và INT8 vẫn thử nghiệm. Xem reports/rc634_selected_tests.log.

Đo tại máy đích: `uv run python -m vnvoice.tts_benchmark --profile performance --warmup --suite --thread-sweep`. Đối chứng mẫu giọng: `uv run python -m vnvoice.tts_benchmark --warmup --suite --threads 4 --compare-reference --reference "D:/voice/sample.wav"`. Chỉ chạy khi môi trường và model đã cài; thay đường dẫn bằng mẫu thực tế. RTF thấp hơn là nhanh hơn, không chứng minh chất lượng âm thanh.

