# RC578 – Intelligent Workflow Consolidation

Phạm vi: hợp nhất vòng đời EmbeddingCache chính của Sherpa giữa refine và split_mixed_clusters. Khởi tạo lười, dùng chung cache bộ nhớ và extractor nếu đã nạp; đóng trong finally, đóng model đối chứng phụ trước khi split. Giữ nguyên thuật toán, điều kiện bật thử nghiệm, kết quả đầu ra và cấu hình số người nói. Không thêm phụ thuộc.

Khi hai giai đoạn cùng cần embedding, số đối tượng cache chính giảm 2 xuống 1; không khẳng định thời gian suy luận giảm 50%. Khi cố định số người nói không tạo cache. Kiểm thử giả lập kiểm tra vòng đời, ngoại lệ và đầu ra; chưa chạy model ONNX thật.

38 test chọn lọc đạt; 200 test mở rộng đạt, 1 bỏ qua (có giao nhau). Chưa chạy hồi quy toàn bộ, GUI/DPI/RAM Windows và benchmark AI thật. Phạm vi ASR, TTS, giao diện toàn bộ chưa hoàn thiện.
