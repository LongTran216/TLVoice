# RC666 – Unified Subtitle Transaction Intelligence

Kế thừa RC665. Ba luồng bổ sung lời thoại, kiểm chứng nội dung và căn chỉnh timecode dùng chung ranh giới rollback snapshot của editor. Nội dung và timecode dùng bộ kiểm tra đề xuất chung; timecode được kiểm tra lại theo trạng thái bảng sau ghi. Bỏ decorator lịch sử trùng trên kiểm chứng nội dung. Giữ luồng duyệt riêng và cơ chế bảo vệ cũ.

Bộ lập kế hoạch hỗn hợp thuần Python kiểm tra đề xuất bổ sung, sửa chữ và sửa timecode trên cùng snapshot: từ chối sửa chữ và thời gian cùng câu, câu khóa/karaoke, chồng lấn câu bổ sung, timecode không hợp lệ và câu trùng mới. Chưa nối chế độ hỗn hợp vào giao diện hoặc bộ điều phối. Phục hồi vẫn dùng bộ lập kế hoạch riêng hỗ trợ thay placeholder. Không tự áp dụng đề xuất hoặc tự xuất phụ đề.

Kiểm thử chọn lọc: 97 đạt, 1 bỏ qua (PySide6). Chưa kiểm thử Windows/DPI, toàn bộ suite hoặc model/video thật. Không thêm model. Snapshot rollback phụ thuộc cơ chế khôi phục editor hiện tại; autosave hiện ghi cảnh báo khi lỗi, không bảo đảm giao dịch bền vững trên đĩa. Chưa tách thời gian chờ duyệt khỏi ASR hoặc khôi phục giữa lượt suy luận.
