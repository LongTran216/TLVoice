# RC570 – Nghiệm thu tích hợp (ứng viên)

- Nguồn: ZIP RC569; không thay đổi model, thuật toán AI hay phụ thuộc.
- Công cụ production_acceptance: schema 5, mở rộng fingerprint tới tài nguyên hình ảnh, dấu phiên bản, fixture media, launcher và cấu hình. Không hash báo cáo/cache sinh ra. Đây không phải chữ ký bảo mật hoặc hash toàn bộ bản cài.
- Từ chối JUnit có nhiều kết quả loại trừ nhau trên một testcase.
- Kiểm thử PCM đa tiến trình: truyền PYTHONPATH cho process con; giữ nguyên assertion single-flight và dữ liệu byte.
- 87 test tích hợp RC561–569, production evidence và media integrity đạt. 46 test workflow/checkpoint đạt sau khi sửa import của process con.
- Full pytest bị timeout ở khoảng 12%, chưa có XML hoàn chỉnh; không tuyên bố full pass.
- 1169 tệp Python qua ast.parse. PySide6 không có trong môi trường. Chưa nghiệm thu Windows 11, DPI, model thật, RAM, chất lượng nhận dạng/phân vai/TTS hoặc pipeline AI liên hoàn.

## Nghiệm thu tại máy đích

Sau khi cài đặt đúng môi trường, chạy PowerShell từ thư mục VNVoice:

```powershell
.\VERIFY_PRODUCTION.bat --output reports/rc570-windows --tests --test-shard-size 50 --timeout 900
```

Để kiểm tra model, dùng thư mục output mới và thêm `--models --speech "D:\test\speech.wav" --model medium`. Thay đường dẫn bằng WAV thật. Các shard độc lập; không thay thế hoàn toàn lượt chạy pytest một tiến trình. Không có chứng nhận chất lượng AI chỉ từ smoke test.
