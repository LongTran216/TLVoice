# RC626 – Adaptive Tail Planning

Giảm đoạn đuôi dư thừa trong chế độ adaptive khi có thể kết thúc trong hai đoạn, giữ ranh giới đoạn văn và cụm bảo vệ. 207 kiểm thử chọn lọc đạt. Xem docs/RC626_TAIL_PLANNING_VI.md.

Điều kiện: phần còn lại dài hơn một và không quá hai giới hạn đoạn; không vượt ranh giới đoạn văn đã chọn, không cắt trong cụm bảo vệ. Không thay đổi semantic-only hoặc basic; giữ giới hạn CJK. Định danh checkpoint đã bao gồm danh sách đoạn nên chỉ kế hoạch thay đổi mới mất khả năng khớp.

Kiểm thử: 207 passed in 8.19s, xem reports/rc626_selected_tests.log. Chưa kiểm thử model thật, Windows GUI, toàn hệ thống; chưa chứng minh cải thiện tốc độ hay ngữ điệu thực tế. Cache thử nghiệm và INT8 giữ nguyên.
