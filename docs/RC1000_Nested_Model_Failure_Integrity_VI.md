# RC1000 – Nested Model Failure Integrity

Nền RC999. Khi lỗi tác vụ con đã sử dụng Whisper/RapidOCR bị bắt ở tác vụ ngoài, cache liên quan được đánh dấu và thu hồi lúc kết thúc scope ngoài (thành công hoặc thất bại). Không thu hồi ngay khi scope con thất bại, tránh ảnh hưởng tham chiếu đang sống. Tác vụ con không dùng model không đánh dấu cache. Chính sách bảo thủ: ngay cả khi tác vụ sau trong cùng scope sử dụng thành công model đó, cache vẫn bị thu hồi cuối scope. Không ngăn tái sử dụng trong cùng scope. Không đổi TTL, ngưỡng RAM, model hay tham số nhận dạng.

Kiểm thử: 6 trường hợp mới, 26 trực tiếp, 244 hồi quy chọn lọc (bao gồm trực tiếp). Xem reports/rc1000*. Chưa kiểm thử model thật, RAM cao điểm, WER/DER, GUI Windows/DPI hoặc toàn bộ suite. Đây là bản ứng viên tích hợp tài nguyên, chưa hoàn thành toàn bộ phạm vi tổng hợp hệ thống RC1000.
