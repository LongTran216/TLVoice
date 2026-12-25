# RC602 – Unified TTS Quality Recovery (ứng viên mã nguồn)
- Dùng chung ngân sách tối đa 20 lượt tạo lại cho mỗi lần kiểm chứng TTS dài và lồng tiếng. Ưu tiên CER cao, giữ thứ tự xử lý ổn định; phần vượt ngân sách giữ cờ review và retry=limit. CER không phải bằng chứng chắc chắn lỗi phát âm.
- Không lấy khóa model cho lượt phục hồi không có câu bị đánh dấu. Kiểm tra tính hợp lệ và thứ tự báo cáo ASR lần hai trước khi thay thế audio trong TTS dài. Tận dụng checkpoint ASR hiện có cho lượt đối chứng lại.
- Đối chứng giả lập 100 đoạn bị đánh dấu: giới hạn 20 lượt tạo lại, 80 đoạn giữ nguyên; lồng tiếng vốn đã có giới hạn 20, nay ưu tiên CER. Không thay đổi engine, model, cấu hình cache thử nghiệm, hoặc kiểm chứng ASR toàn bộ khi người dùng bật.
- 206 kiểm thử chọn lọc đạt (10,88 giây), gồm 5 test mới. Chưa nghiệm thu GUI Windows, model thật, tốc độ hoặc chất lượng nghe, hồi quy toàn hệ thống. Không thêm model/thư viện.

