# RC943 – End-to-End Recognition Quality Audit

## Thay đổi đã triển khai
- Bổ sung `strict_content` vào `recognition_diagnostics` của benchmark nhận dạng hiện có. Chuẩn hóa Unicode NFC, thu gọn khoảng trắng, giữ chữ hoa/thường, dấu câu và ranh giới từ. Không thay đổi CER/WER truyền thống.
- `strict_content` chứa policy, reference_chars, edits và cer. So sánh hai báo cáo cùng policy và số ký tự tham chiếu; từ chối số liệu không nhất quán. Nếu chỉ một báo cáo có chỉ số mới hoặc không có ký tự tham chiếu, kết luận inconclusive (trừ khi có tiêu chí khác thất bại).
- Tổng hợp strict CER theo median số lỗi từng clip, sau đó chia tổng lỗi cho tổng ký tự chuẩn. Chỉ công bố kết quả tổng khi mọi clip và lần lặp có dữ liệu phù hợp. Báo cáo số clip đủ dữ liệu.
- Không thay đổi ASR, lựa chọn giả thuyết, timecode, model hay giao diện.

## Ví dụ đối chứng thuật toán
| Chuẩn | Dự đoán | CER cũ | CER nghiêm ngặt |
|---|---|---:|---:|
| 1.5 | 15 | 0 | 1/3 |
| Không, đi | Không đi | 0 | 1/9 |
| now here | nowhere | 0 | 1/8 |
| US | us | 0 | 2/2 |

Đây là kiểm thử dữ liệu văn bản, không phải benchmark model thật. CER nghiêm ngặt có thể phạt khác biệt dấu câu, chữ hoa hoặc phân đoạn (đặc biệt khi tách cue giữa từ); không phải chỉ số ngữ nghĩa hay độ chính xác âm học. Không tự bật/tắt tính năng nhận dạng dựa trên chỉ số này. Hai báo cáo cũ đều thiếu chỉ số mới vẫn theo quy tắc cũ; cần chạy lại cả hai với harness RC943 để so sánh mới.

## Chạy cùng harness trên Windows
Từ thư mục VNVoice của RC943, dùng PowerShell (đổi đường dẫn theo máy):
```powershell
$env:VNVOICE_BENCHMARK_ROOT = 'D:\tool\RC942\VNVoice'
.\BENCHMARK_RECOGNITION.bat run 'D:\test\clip.mp4' 'D:\test\reference.srt' 'D:\test\rc942.json' --model small --language zh --mode adaptive
Remove-Item Env:VNVOICE_BENCHMARK_ROOT
.\BENCHMARK_RECOGNITION.bat run 'D:\test\clip.mp4' 'D:\test\reference.srt' 'D:\test\rc943.json' --model small --language zh --mode adaptive
.\BENCHMARK_RECOGNITION.bat compare 'D:\test\rc942.json' 'D:\test\rc943.json'
```
Tham chiếu SRT cần được người nghe kiểm chứng cùng nguồn/ngôn ngữ. Đảm bảo cùng model, CPU, thư viện, FFmpeg, thiết lập và điều kiện tải nền. Dùng `BENCHMARK_SUITE.bat` cho nhiều clip; xem manifest `examples/recognition_suite_demo.json`. Harness chạy không cache; không đo tốc độ resume. Kiểm tra báo cáo trạng thái completed và bằng chứng runtime, không coi quality_gate passed là chứng nhận phát hành.

## Nghiệm thu
460 kiểm thử chọn lọc đạt, 0 thất bại; 22,87 giây. Bao gồm 9 trường hợp RC943 (4 tham số hóa khác biệt nội dung, Unicode, gate, thiếu dữ liệu, số liệu sai, tổng hợp suite). Xem reports/rc943_regression.log.
Chưa có dữ liệu âm thanh gán nhãn thực tế hoặc kiểm thử model thật, toàn suite và DPI Windows. Chưa triển khai hợp nhất pipeline, nhận dạng nhiều người nói chồng nhau hoặc tự sửa nội dung. Không tuyên bố tăng tốc ASR hoặc cải thiện WER/CER thực tế.
