# RC987 – Reuse PCM in packed ASR recovery

- Tái sử dụng vùng PCM đã lưu ở bước lập kế hoạch để xếp hạng các cụm khi ngân sách nhận dạng hạn chế, giữ nguyên chính xác cửa sổ trung tâm.
- Giữ lại riêng PCM của vùng chưa giải quyết để chuẩn bị lượt đối chứng; giải phóng khi dùng hoặc bỏ qua. Không tăng giới hạn cache lập kế hoạch 4 MiB, nhưng kéo dài thời gian giữ cache sang lượt đối chứng (có thể tăng RAM đồng thời với bộ đệm của lượt này).
- Khi cache không có mẫu, dùng đường đọc WAV cũ; không thay đổi model, ngưỡng, thứ tự xếp hạng hay tham số ASR.
- Báo cáo thêm rank_pcm_hits, rank_pcm_bytes_avoided, alternate_pcm_hits, alternate_pcm_bytes_avoided.
- Kiểm thử đối chứng cùng thuật toán với cache 0 và cache hữu hạn: 2 cửa sổ xếp hạng tránh đọc 64.000 byte, 1 vùng đối chứng tránh đọc 32.000 byte; đầu vào float32 giống từng phần tử. Đây là số byte đọc logic, không phải số byte đọc vật lý hay benchmark thời gian model.
- 77 kiểm thử packed ASR và 74 kiểm thử chọn lọc (có trùng nhau). Chưa nghiệm thu model thật, Windows, Qt, DER/WER, RAM tổng, toàn suite.
