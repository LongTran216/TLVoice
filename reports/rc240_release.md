# RC240 – Precision Dialogue Recovery

- Nhận dạng tại điểm timeline, nhận dạng vùng và duyệt bổ sung câu.
- Quét bù VAD hai lớp ở các khoảng chưa có phụ đề; giữ ngân sách ASR hiện có.
- Bảo vệ câu thật, câu khóa, giữ timecode từng câu; hỗ trợ thay câu mẫu.
- 15 test chuyên biệt đạt; hồi quy chia 21 nhóm: 2592 đạt, 0 thất bại, 0 lỗi, 7 bỏ qua.
- Lượt chạy tuần tự bị timeout; kết quả chính thức là các nhóm JUnit hoàn tất.
- Dữ liệu mẫu: reports/rc240_sample_analysis.json là phép rà soát WebRTC VAD chẩn đoán, không phải Silero hoặc ASR thực.
- Chưa nghiệm thu Windows/PySide6, model thật, Portable Offline; chưa xác nhận giảm tỷ lệ bỏ sót bằng transcript chuẩn.
- Phục hồi hình ảnh và âm thanh theo lộ trình cũ chưa triển khai trong RC240.
