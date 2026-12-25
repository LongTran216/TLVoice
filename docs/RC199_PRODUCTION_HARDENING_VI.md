# RC199 – Production Hardening

- Đồng bộ tên EXE RC199 giữa trình đóng gói và trình kiểm tra Portable. RC198 còn tìm EXE RC190 trong trình kiểm tra.
- Báo cáo nghiệm thu schema 2 ghi phiên bản mã nguồn và phiên bản package đã cài (null nếu không có metadata).
- Tách thư mục dữ liệu thử nghiệm khởi động, hồi quy, model smoke để tránh dữ liệu khởi động ảnh hưởng hồi quy.
- Không thay đổi các thuật toán TTS, ASR, OCR, Sherpa, mã hóa hoặc ngưỡng RAM.

## Nghiệm thu trên Windows

```
VERIFY_PRODUCTION.bat --output reports\acceptance-rc199 --tests --models --speech D:\Test\speech.wav --model small
```

Đường dẫn báo cáo phải chưa tồn tại. Đây là smoke test, không phải chứng nhận chất lượng giọng, DER/CER, hiệu năng hoặc Portable offline. Kiểm thử GUI Windows, benchmark model thật, worker trong EXE, tự phục hồi lồng tiếng, quota cache toàn hệ thống và điều phối RAM xuyên tiến trình còn tồn đọng. Không hạ tiêu chuẩn để công nhận RC200 ổn định.
