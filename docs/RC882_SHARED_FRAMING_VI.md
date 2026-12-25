# RC882 – Đồng bộ quy tắc khung hình

Kế thừa RC881. Hàm crop_anchor dùng chung giữa frame_filter và preview_geometry; cửa sổ thiết kế giữ kích thước ảnh giải mã trước khi giảm kích thước thumbnail. Nút chuyển khung nguồn/dọc của Video & Lồng tiếng nhớ độ phân giải dọc gần nhất trong phiên (mặc định 720 × 1280). Không đổi preset mã hóa hoặc model.

Kiểm thử 22 tổ hợp vị trí cắt ngang/dọc bằng FFmpeg thật với gradient tổng hợp, so sánh pixel giữa đầu ra và dự đoán hình học, dung sai 4/255 do làm tròn pixel/chroma. Đây không phải kiểm thử giao diện Qt hoặc toàn bộ render video. Chưa kiểm chứng SAR khác 1, xoay metadata, phụ đề, nền mờ hoặc Windows DPI. Không benchmark ASR.

Nhóm hồi quy chọn lọc: 144 đạt.
