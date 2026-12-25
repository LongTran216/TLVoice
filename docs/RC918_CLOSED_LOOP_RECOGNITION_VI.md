# RC918 – Indexed Closed-Loop Recovery

RC917 đã có ngân sách phục hồi, kiểm tra PCM, checkpoint và phân tầng chứng cứ. RC918 tối ưu đường nóng của đối chứng PCM gốc: lập chỉ mục vùng phủ sau pha chính, truy vấn vùng cục bộ và cập nhật ngay khi chấp nhận cue. Chỉ mục gộp delta mỗi 64 khoảng; bỏ qua placeholder đúng như thuật toán cũ. Không thay đổi ngân sách, model, ngưỡng, chất lượng chấp nhận, hoặc tự động sửa lời thoại. Không coi vùng phủ là độ chính xác nhận dạng.

Báo cáo mới: raw_coverage_index_queries, raw_coverage_index_rebuilds. Kiểm thử ngẫu nhiên xác nhận tương đương full scan qua các lần cập nhật; kiểm tra cả placeholder và biên. Không bổ sung model.

Giới hạn: đây là mã nguồn nâng cấp, không phải gói runtime offline đầy đủ. Chưa benchmark ASR thực, Windows/Qt/DPI thực hoặc toàn bộ suite. Mục tiêu giảm 25% thời gian phục hồi và 30% lượt suy luận không được xác nhận; bản này không thay đổi số lượt suy luận. CTC/VAD và các điều kiện bảo vệ hiện có được giữ nguyên, không triển khai thêm engine CTC mới.

## Microbenchmark (synthetic, local CPU, includes index build)

```
1000 cues, 500 queries: baseline 0.116627s, indexed 0.001116s, speedup 104.54x; identical=True
10000 cues, 500 queries: baseline 1.419549s, indexed 0.004441s, speedup 319.66x; identical=True
```
