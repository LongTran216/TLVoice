# Hướng dẫn RC7 rc15

1. Nếu video có phụ đề mềm (ví dụ MKV), chọn **Trích phụ đề mềm (không OCR)**, chọn đúng luồng ngôn ngữ. Xuất nội dung SRT, không giữ toàn bộ định dạng ASS. Nếu không có luồng văn bản, dùng OCR.
2. Phụ đề cứng: chọn ROI vừa bao chữ; thử RapidOCR hoặc Tesseract Fast, chọn đúng ngôn ngữ. Dùng 4 ảnh/giây cho cân bằng, 2 ảnh/giây nếu chấp nhận nguy cơ bỏ sót câu ngắn, 12 ảnh/giây nếu cần quét kỹ.
3. Căn kỹ PTS tăng thời gian xử lý: bật khi cần. Hybrid chỉ khi cần kết hợp ASR. Kiểm chứng chéo chỉ với RapidOCR và model Tesseract đã chuẩn bị; có thể tốn thêm CPU.
4. Đọc thời gian quét, PTS, tổng ở thanh trạng thái và báo cáo review JSON. So sánh cùng video, ROI, engine, model và thông số; bật Quét lại từ đầu khi benchmark để tránh ảnh hưởng checkpoint. Báo cáo cũ của crosscheck không được dùng lại bởi thay đổi identity.
5. Cài/kiểm tra: INSTALL.bat, VERIFY.bat, VERIFY_WORKSPACE.bat, VERIFY_DPI.bat. Mở START_VNVOICE.vbs. Không cần thêm dependency ngoài bản trước.
6. Đánh giá dữ liệu có nhãn: `uv run --no-sync python -m vnvoice.quality_acceptance du_lieu.json --output reports/quality.json`. JSON là danh sách cặp reference/prediction hoặc object reference_segments/prediction_segments/cues. Nhãn nhân vật cần đối chiếu trước. Đây không phải chứng nhận tự động chất lượng model.
7. Portable vẫn là candidate; cần chuẩn bị model, runtime, thử chạy máy Windows sạch ngắt mạng. Không tự tải model nặng.
