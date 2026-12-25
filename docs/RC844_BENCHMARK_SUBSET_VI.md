# RC844 – Comparable Speech Recognition Benchmark

RC843 đã có bộ benchmark CER, WER, độ phủ, sai số biên, RTF và RAM. RC844 sửa lỗi so sánh sai số biên trên hai tập câu khác nhau. Mỗi câu tham chiếu khớp duy nhất được định danh SHA-256 từ văn bản chuẩn hóa và hai biên. So sánh P95 chỉ được đánh giá khi hai tập định danh giống nhau; khác tập hoặc chỉ một báo cáo có định danh thì chưa đủ bằng chứng. Mất số câu khớp vẫn là lỗi riêng. Hai báo cáo cũ đều không có định danh vẫn dùng chế độ so sánh tương thích cũ, nhưng production gate không chấp nhận thiếu định danh. Tập câu lặp, chia/gộp, không giao nhau hoặc sai văn bản vẫn không được ghép. Không phải đo forced alignment.

Chạy cùng harness RC844 cho cả RC843 và RC844 từ PowerShell trong thư mục VNVoice RC844. Chuẩn bị SRT nguyên ngữ được con người kiểm chứng biên và nội dung, cùng nguồn. Sửa bản sao examples/recognition_dialogue_ab.json với đường dẫn thực, ngôn ngữ và model đã cài. Ba nhóm clip: lời rõ, lời nhỏ/ngắn, nhạc nền/tiếng ồn. Không chạy hai suite đồng thời.

```powershell
.\BENCHMARK_SUITE.bat run "D:\test\manifest.json" "D:\test\rc843-suite" --target "D:\VNVoice_RC843\VNVoice"
.\BENCHMARK_SUITE.bat run "D:\test\manifest.json" "D:\test\rc844-suite"
.\BENCHMARK_SUITE.bat compare "D:\test\rc843-suite\suite.json" "D:\test\rc844-suite\suite.json" --production
```

Đường dẫn chỉ là ví dụ. Thư mục kết quả phải mới. Báo cáo JSON và prediction.srt được lưu từng job. Dùng cùng máy, model, thư viện, công cụ, điều kiện tải nền; model phụ phải kiểm tra thủ công. RTF = thời gian xử lý / thời lượng nguồn; RAM RSS được lấy mẫu, không phải đỉnh tuyệt đối. Production gate hiện có đòi hỏi >=3 nguồn khác nhau, >=3 lần/clip, tốc độ >=1.10x và tăng RAM lấy mẫu <=256 MiB, không tự phát hành. Đây là gate tăng tốc, không phù hợp làm tiêu chí duy nhất cho nâng cấp chất lượng. Khi thay tập khớp, xem độ phủ/CER/WER và kiểm tra thủ công; không kết luận P95 tốt hơn. Cả hai target dùng cùng mã scorer RC844, nhưng hàm chuẩn hóa và bộ đọc phụ đề vẫn lấy từ target; RC843 và RC844 giữ nguyên hai thành phần này.

Kiểm thử chọn lọc: 200 đạt trên Linux; 6 trường hợp mới. Không chạy model ASR thật, không đo tốc độ thật, không thay thuật toán nhận dạng hoặc GUI. Không thêm phụ thuộc/model. Xem thêm RC153_REAL_MODEL_ACCEPTANCE_VI.md.
