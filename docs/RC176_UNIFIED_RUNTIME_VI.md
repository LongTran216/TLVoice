# RC176 – Unified Runtime & Resource Intelligence

Nền RC175. Không tạo thêm scheduler hoặc lock AI độc lập. Sửa điều kiện reclaim model nhàn rỗi để không giải phóng model từ bên trong scope AI đang chạy trên cùng luồng (RLock có tính tái nhập). Giữ nguyên hành vi giải phóng TTS tường minh khi chuyển engine theo yêu cầu.

- Dùng chung hàm tạo environment giới hạn thread native cho worker audiobook và phân vai, không sửa environment cha; bao gồm OMP, MKL, OpenBLAS, NUMEXPR, BLIS, UTF-8 và tokenizer.
- Audiobook truyền giới hạn CPU từ tiến trình cha qua request; child cpu_budget không vượt giới hạn cha, vẫn giảm khi thiếu RAM. Không phải giới hạn CPU cứng của hệ điều hành, SDK có thể không tuân thủ thread hints.
- Cache consensus ASR đọc trước khi xin model scope; cache miss kiểm tra lại trong scope chung rồi mới suy luận. Hai yêu cầu cùng khóa trong cùng tiến trình dùng lại kết quả đã lưu, không tạo lock riêng gây đảo thứ tự khóa. Kiểm tra lại identity trước lưu; SHA-256 và khóa cache hiện có giữ nguyên phương pháp (khóa vẫn chứa phiên bản VNVoice). Cache miss có thêm lượt đọc identity; không khẳng định tăng tốc tổng thể. Cache hit không tự xin admission, đường gọi bên ngoài có thể đã giữ model scope.
- Không thay đổi mặc định tính năng thử nghiệm, không bổ sung dependency. Không thay thế checkpoint sản xuất bằng audit log.

## Còn tồn đọng
Worker isolation và admission chưa thống nhất xuyên CLI/API/GUI hay nhiều tiến trình; cache khác loại chưa hợp nhất định danh hoặc quota toàn cục. Chưa nghiệm thu model thật, Windows, Portable Offline, toàn bộ suite. Adaptive Batch ASR, Foreground OCR, Hybrid, phân vai DER/giới tính, natural dubbing, content cache, adaptive chunks vẫn cần nghiệm thu thực tế. Proxy timeline switching, audiobook timeline, phục hồi nền phức tạp và khử trùng lặp vật lý chưa hoàn thành. Không tự bật mặc định các thử nghiệm.
