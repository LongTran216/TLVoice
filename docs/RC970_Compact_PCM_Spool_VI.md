# RC970 – Compact PCM Spool

Thay track memmap toàn thời lượng bằng tệp PCM float32 tuần tự chỉ chứa mẫu đã ghi khi track dài hơn 600 giây và chế độ căn chỉnh không cho chồng giọng. Xuất WAV tạo lại khoảng im lặng theo khối, giữ hệ số gain toàn track, kiểm tra số mẫu, hủy và xuất nguyên tử. Chế độ off và track ngắn không đổi. Checkpoint không đổi.

Kiểm thử 602 giây, 24 kHz, hai đoạn 2400 mẫu: kích thước logic track trung gian từ 57.792.000 xuống 19.200 byte, giảm 57.772.800 byte (99,9668%). Không phải mức giảm dung lượng ổ đĩa thực tế vì memmap cũ có thể sparse; không tính WAV đầu ra, checkpoint hoặc các tệp khác. Không đo RAM/tốc độ toàn tác vụ. Đối chứng WAV từng byte với hàm xuất RC969 cho gain 1 và 0,37. 13 test trực tiếp; 67 test hồi quy (bao gồm test trực tiếp). Linux, TTS giả lập, chưa nghiệm thu Windows/Qt/model thật.
