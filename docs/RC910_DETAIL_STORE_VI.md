# RC910 – Multi-region timeline detail
- Giữ tối đa 64 vùng chi tiết trên mỗi snapshot nguồn, loại vùng được thêm/cập nhật lâu nhất khi đầy.
- Các vùng giao nhau được vẽ theo thứ tự cập nhật, vùng mới phủ lên vùng cũ. Không nội suy dữ liệu chưa giải mã.
- Bỏ yêu cầu giải mã trùng chính xác mode/path/start/end khi dữ liệu vẫn trong bộ nhớ. Không bỏ qua vùng chỉ giao một phần.
- Giữ giới hạn RC909: 120 giây/audio nguồn, 600 giây/lượt, 8 nguồn mỗi lớp, 512 điểm waveform. Không thay đổi engine AI.
- Xóa chi tiết khi timeline bị reset hoặc nguồn/cấu hình thay đổi. Không lưu lịch sử mới ra đĩa.
- 93 kiểm thử chọn lọc đạt trên Linux; chưa nghiệm thu Qt Windows, chưa benchmark FFmpeg mới hoặc toàn bộ suite.
