# Hồ sơ nhân vật RC74

1. Phân vai, duyệt và khóa ít nhất hai câu sạch dài từ 1,8 giây của cùng nhân vật.
2. Mở Nhân vật và giọng, chọn vai và giọng TTS. Bấm Lưu hồ sơ nhân vật, chọn JSON riêng cho bộ phim.
3. Trong tập mới, phân vai, chọn một nhân vật rồi bấm Đối chứng hồ sơ và mở JSON.
4. Kiểm tra đề xuất, dùng Quản lý vai và bảng giọng để áp dụng thủ công.

Hồ sơ chứa embedding giọng nói và tên giọng, không chứa WAV. Giữ riêng tư và chỉ sử dụng mẫu có quyền sử dụng. Có thể xóa hồ sơ bằng cách xóa JSON. Cần cùng model embedding.onnx. Điểm cosine không phải xác suất; ngưỡng chưa được hiệu chỉnh trên phim thực tế.
