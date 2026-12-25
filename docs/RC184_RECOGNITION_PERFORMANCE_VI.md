# RC184 – Recognition Performance & Regional Evidence Coordination

Nền: RC183. Hoàn thiện một tồn đọng RC183: cache bằng chứng theo vùng của CTC và ASR đối chứng độc lập nay dùng khóa liên tiến trình đã có (evidence_lock). Cache hit được đọc trước khi xin model lease; miss kiểm tra lại dưới model lease, sau đó dưới khóa file; chỉ công bố kết quả khi có khóa và giá trị hợp lệ. Nếu hệ thống file không hỗ trợ khóa, vẫn suy luận nhưng không công bố cache. Timeout khóa giữ nguyên chính sách 600 giây và có thể hủy. Kết quả CTC None là kết quả âm hợp lệ, không bị nhầm với cache miss. Không thay đổi khóa nội dung/schema RC183; namespace do caller xác định theo nguồn/model. Có thể cache miss khi đổi version. Không nới quy tắc chấp nhận câu hay nội dung. Các vùng khác nhau có thể cùng khóa stripe (256 stripe), có thể chờ nhau. Khóa model là process-local, không phải bộ điều phối RAM toàn máy. Cache hit không cần model lease riêng nhưng luồng transcribe_video vẫn có lease ngoài.

Đồng bộ tên Portable EXE/ZIP với RC184. Không thêm dependency. Không bật mặc định các thuật toán thử nghiệm.

## Tồn đọng
- RC170: Batch ASR, Hybrid, Foreground OCR cần nghiệm thu dữ liệu/model thật; Foreground chưa đạt tiêu chí tốc độ. Chưa thay đổi thuật toán OCR/Whisper lần này.
- RC171–172: phân vai, chất giọng, timecode và lồng tiếng cần nghiệm thu model thật.
- RC162–169,173: Adaptive Chunk Planning, tốc độ TTS, cache audio, giảm trùng lặp dung lượng vật lý cần tiếp tục.
- RC174–179: Proxy VFR, Qt Windows, Audiobook Timeline cần kiểm chứng; phục hồi nền phức tạp chưa nghiệm thu.
- RC176–183: cache regional đã bổ sung điều phối; Worker Isolation và điều phối RAM toàn máy chưa hoàn tất.
- RC182: nguyên nhân OCR gián đoạn chưa xác định. Nút đề xuất phương pháp vẫn loại bỏ.
- Portable Offline: chưa xây dựng và nghiệm thu Windows 11 Python 3.11.
