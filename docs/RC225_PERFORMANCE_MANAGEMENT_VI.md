# RC225 – Performance & Smart Management

- Đồng bộ thư viện dùng chung bộ lập kế hoạch; nhận dạng tên trùng và nhiều đăng ký mất nguồn cùng tên, không tự gán trong trường hợp mơ hồ. Không coi nguồn không truy cập được là đã mất. Xác nhận gỡ bằng bản ghi ID/tên/đường dẫn từ chính bản xem trước.
- Tự đồng bộ dùng lại danh sách file đã quét, mỗi file lấy metadata một lần khi tạo chữ ký, chỉ lưu chữ ký sau khi thành công. Sau đồng bộ thủ công không quét lại trong refresh. Bỏ dựng lại ba combo giọng nếu danh sách tên không đổi.
- Kiểm tra timecode hữu hạn và khoảng bắt đầu/kết thúc hợp lệ trước khi sắp xếp kế hoạch lồng tiếng. Không thay đổi engine hoặc thuật toán nhận dạng.
- Không có phụ thuộc bắt buộc mới; vẫn ưu tiên Windows 11 CPU-only 16GB.
- Giới hạn: sửa đường dẫn theo tên duy nhất vẫn là suy đoán, cần nghe kiểm chứng; quét thư viện vẫn chạy trên GUI thread. Chưa đo tốc độ đầu cuối, RAM, WER/CER hoặc độ chính xác speaker trên model thật. Chưa nghiệm thu Windows/DPI/Portable, chưa chạy toàn bộ suite. Đồng bộ TTS nâng cao RC224 vẫn tồn đọng.
- Tiếp theo: RC226 tối ưu worker và tài nguyên, đo thời gian từng giai đoạn bằng media thật; RC227 đánh giá nhận dạng/timecode và speaker theo dữ liệu chuẩn; RC228 nâng cao đồng bộ TTS và nghiệm thu hồi quy. Đây là đề xuất, chưa triển khai.
