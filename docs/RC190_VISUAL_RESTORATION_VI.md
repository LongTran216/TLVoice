# RC190 – Visual Restoration & Removal Completion

Tối ưu đường xuất Pro bằng cách sửa crop trên frame thuộc quyền sở hữu của encoder; preview vẫn giữ bản sao. Chỉ so sánh pixel trong crop thay vì toàn frame khi sửa stroke thành công. Khi không có vùng chữ, export trả lại frame ban đầu. Giữ nguyên ngưỡng morphology, mặt nạ, Telea và full-frame fallback; không thay đổi OCR hay chính sách chất lượng. Không bổ sung dependency.

Benchmark Linux, OpenCV một luồng, 20 lần mỗi đường, median, 1920x1080 tổng hợp, ROI 1920x230, không tính copy đầu vào chuẩn bị fixture: không chữ RC189 3.925 ms / RC190 3.207 ms; có chữ 12.182 / 7.454 ms. Hai đầu ra khớp từng pixel và cờ modified. Không phải benchmark toàn tác vụ.

Tồn đọng: phục hồi nền phức tạp, continuity mask, VFR, đánh giá trên video thật, Windows, model native, Portable worker, tự phục hồi thiếu RAM, điều phối xuyên tiến trình, quota cache, watchdog. Không coi các mục đó đã hoàn thành. RC191 tiếp tục nhận dạng theo lộ trình.
