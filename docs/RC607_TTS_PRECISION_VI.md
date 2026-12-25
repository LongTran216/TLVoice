# RC607 – Đối chứng độ chính xác Turbo ONNX

Ứng dụng chính giữ nguyên FP32. Công cụ độc lập `BENCHMARK_TTS_PRECISION.bat` chạy FP32 và INT8 trong hai tiến trình tuần tự, không áp dụng cấu hình sản xuất, không dùng cache chung và không yêu cầu thư viện mới. Yêu cầu SDK vieneu 3.8.5 và model đã tải đầy đủ (cả đồ thị FP32 lẫn INT8). INT8 có thể cần tải thêm trọng số từ thư mục onnx_int8 của model chính thức; công cụ không tự tải vì sử dụng HF_HUB_OFFLINE trong phiên benchmark.

Đóng VNVoice và các tác vụ nặng trước khi chạy, chọn thư mục kết quả chưa tồn tại:

```
.\BENCHMARK_TTS_PRECISION.bat --output "D:\TTS_Compare_RC607" --threads 4 --repeats 3
```

Có thể thêm `--reference "D:\Voice\sample.wav"` hoặc `--voice "Tên giọng preset"` (không dùng cả hai). Không thay đổi file mẫu trong quá trình đối chứng. Mỗi tiến trình khởi động nóng và tạo 3 văn bản tiếng Việt cho mỗi lượt. Kết quả WAV và metrics.json nằm trong các thư mục fp32/int8. texts.json chứa văn bản kiểm tra; comparison.json chứa tỷ lệ thời gian và RTF, chỉ khi số luồng SDK báo cáo nhất quán và không có lượt nạp lại. Peak RSS là bộ nhớ đỉnh của tiến trình, không phải toàn hệ thống. Tỷ lệ im lặng/cắt đỉnh là chỉ số tín hiệu, không xác minh ngữ nghĩa, độ tự nhiên hoặc đặc trưng giọng. Cần nghe các cặp WAV và kiểm chứng nội dung trước khi dùng INT8 trong sản xuất. Không tự động chuyển engine; lỗi benchmark không thay đổi cấu hình ứng dụng.

Kiểm tra VNNI bảo thủ bằng danh sách tính năng dispatch của NumPy; phiên bản NumPy không công bố AVX-VNNI có thể từ chối cả CPU phù hợp. Không có đường cưỡng bức bỏ qua. Đây không phải xác minh đầy đủ khả năng tăng tốc ONNX. Nếu thiếu model, phiên bản SDK không phù hợp, hoặc không xác nhận được VNNI, benchmark dừng. Nếu một tiến trình lỗi, báo cáo đối chứng cuối không được tạo; WAV đã xuất vẫn được giữ.

Tham chiếu API đúng phiên bản: https://github.com/pnnbao97/VieNeu-TTS/blob/v3.8.5/src/vieneu/v3turbo.py và factory.py cùng tag. Không sửa Prefill/Decode, không thay đổi trực tiếp thuật toán native. Cache thử nghiệm RC598–RC600 giữ nguyên. Mã nguồn engine thay đổi nên hồ sơ CPU cũ có thể không còn hợp lệ. 178 kiểm thử chọn lọc đạt; chưa có model thật, chưa kiểm thử GUI Windows hoặc hồi quy toàn hệ thống. Không có số liệu tăng tốc thực tế.
