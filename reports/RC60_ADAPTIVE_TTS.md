# RC60 — nghiệm thu chọn lọc

Linux Python 3.13.5, FFmpeg thực tế; 62 passed, 1 skipped. TTS mô phỏng, chưa thử Windows/PySide6/model AI.

Mixer: 30 giây, 3 lớp âm thanh giả lập sine, ducking, fade 0.2 giây, normalize=False, 3 lần mỗi bản; trung vị RC59 0.3048 s, RC60 0.2023 s; 2,880,000 mẫu interleaved mỗi đầu ra; chênh lệch tối đa 1 đơn vị PCM16. Không suy rộng sang inference hay LUFS bật.

Timeline: 500 trường hợp ngẫu nhiên đối chiếu chỉ số waveform trong viewport; chưa đo FPS Qt.

Còn tồn: cache phiên ONNX nâng cao, phân bổ tài nguyên, thiết kế lại timeline tổng thể, DPI, kiểm tra chất lượng giọng và đồng bộ trên video thực. Không thêm phụ thuộc bắt buộc.
