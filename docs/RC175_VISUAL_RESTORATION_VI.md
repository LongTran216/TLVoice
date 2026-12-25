# RC175 – Visual Restoration Intelligence

- Cải thiện đường OCR Cân bằng cũ: khôi phục vùng chữ với 12 pixel ngữ cảnh ngoài mặt nạ; dùng chung hàm cho preview và export. Không đổi mặc định Smart Subtitle Removal Pro/FFmpeg, không bật thêm OCR tự động.
- Pro: giới hạn cấp phát và dilation mặt nạ trong vùng hợp nhất của các hộp chữ, giữ nguyên thuật toán Telea. Không phải mô hình phục hồi nền mới.
- Xuất video OCR: xác minh số track audio, thời lượng (sai số tối đa max(250 ms, 2 frame)), dấu vết metadata nguồn, hủy tác vụ trước khi thay thế đầu ra. Kiểm tra VFR hiện có không phải chứng minh CFR tuyệt đối.
- Proxy: trên Windows dùng os.rename độc quyền thay cho hard link; POSIX giữ hard link. Không ghi đè đích tồn tại. Chưa nghiệm thu FAT/exFAT thật hay chuyển proxy trực tiếp vào timeline.

Không thêm dependency. Xem reports/RC175_VALIDATION.md.
