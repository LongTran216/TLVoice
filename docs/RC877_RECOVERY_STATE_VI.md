# RC877 – Tính toàn vẹn bằng chứng và trạng thái phục hồi

Kế thừa RC876. Hai đường phục hồi CTC (khoảng trống và bổ sung nội dung) kiểm chứng cache bằng biên mẫu PCM thực tế, thời lượng tối thiểu 80 ms và số nguyên mili giây. Kết quả sai không được lưu; cache cũ sai bị bỏ qua. None (không có đường căn chỉnh) vẫn được cache trong cùng namespace. Bộ chọn Precise ghi danh sách ranked, rate_deferred, budget_deferred, selected, review_not_ranked trong timing_report.ctc_selection. Không đổi chính sách chọn hoặc ngân sách.

Kiểm thử 207 trường hợp đã chọn, gồm 6 trường hợp mới. Không có benchmark ASR thật, kiểm thử Windows, hay nghiệm thu Preview. Chưa có bộ điều phối tự chuyển phương án hoặc điểm dừng xuyên phiên; chưa hợp nhất cache timing CTC với cache phục hồi. Không thêm model.
