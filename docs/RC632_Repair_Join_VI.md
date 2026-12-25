# RC632 – Repair Join Silence Control

Trong phục hồi hai vế RC631, kiểm tra tối đa 2 giây ở mỗi cạnh trong của WAV PCM16 mono/stereo cùng tần số. Nếu tổng số mẫu zero liên tiếp vượt 600 ms, loại bỏ phần đệm dư, giữ ít nhất 350 ms trong vùng kiểm tra. Không cắt mẫu khác zero, không thay đổi tốc độ hoặc cạnh ngoài; định dạng không tương thích giữ nguyên. Giữ kiểm chứng toàn câu, ngân sách TTS và các điều kiện chấp nhận cũ. Không thêm model hay tùy chọn. Ngưỡng heuristic chưa hiệu chỉnh bằng nghe thực tế; im lặng có nhiễu không được xử lý, khoảng im lặng vượt vùng quét có thể còn dài. Chưa kiểm thử VieNeu/Whisper thật, GUI Windows, toàn bộ test hay chứng minh tăng tốc. Cache thử nghiệm và INT8 giữ nguyên. Hồi quy chọn lọc: 376 đạt (18,09 giây); xem reports/rc632_selected_tests.log.

