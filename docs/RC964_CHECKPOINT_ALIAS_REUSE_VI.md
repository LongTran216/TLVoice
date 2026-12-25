# RC964 – Audited Checkpoint Alias Reuse

Nền RC963. Với model inventory được xác minh, HF_HUB_OFFLINE=1, tốc độ 1.0, cùng tệp mẫu (dấu nguồn và SHA-256), cùng văn bản, hai tên giọng có thể dùng chung bản PCM mới tạo trong cùng phiên. Giữ khóa checkpoint riêng cho từng tên; mỗi bản sao được kiểm tra tín hiệu và đi qua giao dịch công bố cũ. Không dùng bản override, checkpoint cũ hoặc phiên có yêu cầu tạo lại riêng/quality retry làm nguồn chia sẻ. Không thay đổi timecode, DSP hay model.

Kiểm thử: 18 bài trực tiếp (bao gồm RC963, RC615), 205 bài hồi quy TTS/dubbing/shared audio; hai nhóm trùng nhau. Engine giả lập, không phải benchmark model thật. Không đo RAM hay tốc độ toàn pipeline; chưa nghiệm thu Windows/Qt/DPI hay toàn suite. Giới hạn offline, inventory và unity speed là lựa chọn bảo thủ. Không cần model mới. ZIP mã nguồn không chứa runtime/model.
