# RC580 – Unified Recognition Budget

Nguồn: RC579. Thay đổi inference_director.py và recall_verifier.py. Khi một vùng bị từ chối ngân sách thực tế, hoàn trả reservation chưa dùng và xét vùng ngắn hơn theo giới hạn âm thanh còn lại và thứ tự ưu tiên hiện có. Nếu hết số lượt hoặc thời gian, không thử thêm vùng thay thế. Các vùng đã chọn vẫn có thể đọc cache. Vùng bị hoãn giữ nguyên báo cáo unresolved. Không đổi thuật toán, không bật model thử nghiệm.

Kiểm thử mô phỏng: vùng 2 giây đã giữ chỗ, ngân sách 1,1 giây; RC579 không suy luận, RC580 kiểm chứng vùng 1 giây và phục hồi một câu có timecode hợp lệ. Không đo thời gian model thật.

114 kiểm thử chọn lọc đạt, gồm 3 trường hợp mới. Chưa hồi quy toàn bộ, chưa nghiệm thu Windows/GUI/DPI/RAM/model thật. Không cần model mới.
