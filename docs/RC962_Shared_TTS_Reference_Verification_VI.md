# RC962 – Shared TTS Reference Verification

Nền RC961, phiên bản 18.0.150rc962. Không đổi model, tham số suy luận, định dạng âm thanh hay cache key. Không bật tùy chọn chia sẻ audio mặc định.

## Thay đổi

Trong service.synthesize, đường shared audio được bật có điều kiện (VNVOICE_TTS_SHARED_AUDIO=1, HF_HUB_OFFLINE=1 và inventory hợp lệ). Đưa kiểm tra inventory ban đầu lên trước fingerprint; fingerprint đã đọc và kiểm chứng toàn bộ mẫu giọng nên không cần đọc lại ngay trước khi tra cứu cache. Giữ kiểm tra inventory và SHA-256 sau suy luận, trước công bố cache, và trước công bố đầu ra như trước. Kiểm tra hủy trước tra cứu. Fingerprint sử dụng reference_signature gồm ctime, inode, kích thước, mtime và đường dẫn chuẩn hóa thay cho chữ ký không có ctime; ý nghĩa ctime phụ thuộc hệ điều hành.

Số lượt fingerprint trong kiểm thử: cache miss 4 -> 3, cache hit 3 -> 2. Không giảm số lượt TTS inference so với RC961. Kiểm thử cache hit xác nhận đầu ra giống từng byte, thay đổi mẫu giọng không ghi đè đầu ra cũ. Không thay đổi đường TTS mặc định khi shared audio tắt.

## Nghiệm thu

25 lượt kiểm thử trực tiếp, 159 lượt hồi quy mở rộng; có thể trùng một số test. Xem reports/rc962_direct.log và rc962_regression.log. Python/Linux, SDK giả lập; chưa benchmark model thật, RAM, Windows 11, Qt, DPI, toàn suite. Chưa bật reference embedding reuse mặc định; chưa tối ưu các giai đoạn ASR hoặc phân vai. Không phải gói portable đầy đủ runtime/models.
