# RC990 – Tái sử dụng chứng cứ lập cụm ASR

Khi lập cụm, mỗi vùng PCM nguồn bất biến đã được kiểm tra tín hiệu và đo khoảng lặng ở biên. Lượt ghép cụm chính dùng lại thông tin đó; lượt đối chứng dùng thông tin mới đo sau bộ lọc. Khi chia cụm theo ngân sách, cả hai nhánh tiếp tục dùng chứng cứ tương ứng. Không thay đổi khoảng cách tổng hợp, cấu hình model hay điều kiện chấp nhận phụ đề.

Hai bộ kiểm thử: 19 trực tiếp, 54 hồi quy chọn lọc (có trùng). Mẫu Float32 được đối chứng từng phần tử, gồm trường hợp bộ lọc thay đổi khoảng lặng và chia cụm khi cache PCM tắt. Trường hợp hai vùng qua hai lượt giảm 8 xuống 4 lần đo biên; bỏ 4 lượt quét np.any ở bước ghép. Không giảm số lượt suy luận trong kiểm thử này. Không đo tốc độ model thật, WER, DER, RAM, Windows/Qt/DPI hoặc toàn bộ suite. Giả định WAV nguồn bất biến trong tác vụ như trước.
