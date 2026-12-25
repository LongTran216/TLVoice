# Hướng dẫn rc14
Cài đặt INSTALL.bat, kiểm tra VERIFY.bat, VERIFY_WORKSPACE.bat, VERIFY_DPI.bat; mở START_VNVOICE.vbs.
Đánh giá phân vai: tạo JSON gồm reference_segments và prediction_segments, mỗi phần tử gồm start_ms, end_ms, speaker. Hai tập phải dùng cùng nhãn nhân vật đã đối chiếu thủ công. Có thể thêm cues theo định dạng quality_acceptance trước đây.
Ví dụ: {"reference_segments":[{"start_ms":0,"end_ms":1000,"speaker":"A"}],"prediction_segments":[{"start_ms":0,"end_ms":900,"speaker":"A"}]}
Chạy: uv run --no-sync python -m vnvoice.quality_acceptance input.json --output reports/quality.json
DER không phải bằng chứng tăng độ chính xác nếu chưa có kết quả model thực tế. BUILD_PORTABLE.bat tạo ứng viên đóng gói, phải nghiệm thu offline riêng. API trả 409 khi GUI đang giữ khóa tác vụ cùng thư mục dữ liệu.
