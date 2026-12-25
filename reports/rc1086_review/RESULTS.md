# Kết quả RC1086 • 17/12/2026

## Nhận dạng ban đầu

WAV 12 giây tiếng Anh, CPU int8, 3 lượt cho mỗi cặp, không cache. Cấu hình adaptive, precise, recall và rescan-gaps. Thời gian tính bằng giây. RAM là RSS đỉnh quan sát được của cây tiến trình qua các lượt.

| Model | Bản | CER | WER | Giây trung vị | MiB | Lượt Whisper mỗi lần |
|---|---|---:|---:|---:|---:|---|
| tiny | RC1085 | 9.52% | 8.33% | 3.107 | 272.3 | [5, 5, 5] |
| tiny | RC1086 | 9.52% | 8.33% | 3.463 | 278.9 | [6, 6, 6] |
| small | RC1085 | 7.14% | 8.33% | 8.354 | 647.8 | [3, 3, 3] |
| small | RC1086 | 7.14% | 8.33% | 10.224 | 647.2 | [4, 4, 4] |

Không giảm lỗi chữ trên mẫu này. Trung vị tăng khoảng 11,5% với Tiny và 22,4% với Small. Một lượt thử lại giúp tìm được phương án đúng nhưng cần người xác nhận. Đây là phép đo trên một máy dùng chung, không phải cam kết tốc độ. Các phép đo nhận dạng ban đầu được thực hiện trước khi bổ sung hiển thị phương án thử lại trên UI. Không thay đổi bộ giải mã nhận dạng ban đầu sau các phép đo. Các báo cáo đối chứng câu final được chạy lại trên mã nguồn đóng gói.

## Kiểm chứng cùng phụ đề đầu vào

| Trường hợp | Recheck | Bản này |
|---|---|---|
| Tiny | 3 chưa rõ | 1 khớp đúng, 2 cần nghe |
| Small | 3 chưa rõ | 2 khớp đúng, 1 cần nghe |
| Small, cố ý bỏ một từ trong SRT chuẩn | 3 chưa rõ | 1 khớp, 1 cần nghe, 1 đề xuất bổ sung đúng |

Mỗi trường hợp dùng 6 lượt giải mã, 3 câu. Xem cpu/review_* và cpu/missing_* để phân biệt mô phỏng chấp nhận đề xuất với kết quả đã áp dụng. Tệp next là RC1086 Recheck, final là bản này. Với lỗi chủ động tạo, WER mô phỏng giảm từ 8,33% xuống 0% nếu chấp nhận đề xuất. Không dùng tỷ lệ này để suy ra hiệu quả thực tế trên phim.

## Kiểm thử

- gate/acceptance.json ghi 540 lượt unittest và phân tích 1.989 file Python.
- qt.log ghi bốn hệ số hiển thị. gui_replay.log ghi kiểm tra dữ liệu Small trên cửa sổ chính và bảng nghe đối chiếu.
- regression.log ghi kết quả pytest mở rộng. Phạm vi có giao với unittest, không cộng hai số.
- Không chứng nhận Windows, Portable Offline, TTS, Sherpa hay toàn bộ R01–R15. Xem docs/RC1086_REVIEW_CPU_VI.md.

Kết quả pytest mở rộng — 2083 passed, 33 subtests passed in 70.85s (0:01:10)
