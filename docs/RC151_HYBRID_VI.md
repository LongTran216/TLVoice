# RC151 – Smart Hybrid Optimization

## Sử dụng
- ASR nếu chỉ cần lời thoại; không chạy OCR nếu không cần chữ cứng.
- Hybrid + Thông minh: giao diện chọn `smart_hybrid` (8 FPS), OCR nhóm và tinh chỉnh PTS chọn lọc. Chế độ Chính xác giữ 12 FPS. Vùng chữ nên khoanh sát phụ đề.
- Đường Hybrid mặc định Thông minh/Cân bằng vẫn không tự chạy phục hồi bằng hai engine độc lập (như RC149). Khi API/benchmark yêu cầu `recover_missing=True` ở chế độ chọn lọc, phục hồi sử dụng cùng bộ điều phối inference với ASR. Không tự duyệt đề xuất.
- Bật kiểm tra phủ lời thoại để sử dụng hàng đợi phục hồi chọn lọc. Chỉ miễn retry câu nghi vấn do điểm từ thấp khi ASR và OCR khớp chặt chẽ, không có cảnh báo âm học nghiêm trọng. Không dùng OCR để tạo lời thoại hoặc sửa số liệu tự động.
- Đọc `fusion.json`/báo cáo Hybrid: `optional_inference`, `visual_corroboration`, `recovery_budget`, `dynamic_scan`, `ocr_timing`.

## Benchmark
Từ PowerShell tại VNVoice:

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\video.mp4" "D:\test\reference.srt" "D:\test\RC151" --method hybrid --model large-v3-turbo --language zh --mode adaptive --alignment precise --recall --roi 0.08 0.70 0.84 0.29 --ocr-language chi_sim --ocr-profile smart_hybrid
```

Benchmark Hybrid hiện yêu cầu phục hồi bổ sung khi mode khác fast, khác mặc định giao diện Thông minh. Để so sánh cùng cấu hình RC150/151 bằng công cụ strict compare, dùng `--ocr-profile dynamic` ở cả hai phiên bản; để đánh giá thay đổi lưới 12→8 FPS, chạy hai cấu hình tương ứng và đọc báo cáo riêng (strict compare sẽ từ chối cấu hình khác nhau). Chưa có benchmark video thật, không suy diễn tỷ lệ giảm mẫu thành tỷ lệ tăng tốc.
