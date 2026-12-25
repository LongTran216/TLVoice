# VNVoice RC4 – Hoàn thiện cơ chế bảo vệ và phục hồi RAM

## Kết quả kiểm tra đầu vào
- Gói RC4 nguồn: `VNVoice_RC1089_Performance_940MX_RC4(1).zip`
- CRC của ZIP nguồn: đạt.
- Tệp xử lý được rà soát: `src/vnvoice/dubbing_worker.py`.

## Thay đổi trong bản hoàn thiện
- Đã thống nhất ngưỡng chờ phục hồi về 2 GiB.
- Không tự ý thay đổi chất lượng TTS, precision, backend ONNX/CPU hoặc cấu hình GPU.
- Không thay đổi quy tắc không tự chạy lại tác vụ regenerate.
- Không tuyên bố tự phục hồi nếu chưa có checkpoint hợp lệ.

## Phân tích theo ảnh người dùng cung cấp
Giao diện hiển thị RAM còn 2.8 GiB nhưng tác vụ vẫn tạm dừng do RAM thấp. Điều này có thể do ngưỡng chờ phục hồi cao hơn ngưỡng nạp model hoặc do hai số đo khác thời điểm/nguồn. Việc thống nhất ngưỡng chỉ giải quyết trường hợp lệch ngưỡng; cần log runtime trên máy người dùng để kết luận nếu vẫn tái diễn.

## Kiểm thử và giới hạn
- Kiểm tra cú pháp Python cho tệp đã chỉnh sửa.
- Kiểm tra CRC ZIP sau khi đóng gói.
- Chưa thực hiện benchmark trực tiếp trên Dell Vostro 5568 / 8 GB RAM / GeForce 940MX.
- Chưa xác nhận hành vi GUI/Qt thực tế trên máy người dùng.
- Nếu kiểm thử tự động không chạy được do thiếu dependency, báo cáo sẽ ghi rõ, không suy diễn là đạt.

## Kết quả kiểm tra tự động
- py_compile: PASS
- Test: `{"returncode": 0, "stdout": "\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m.\u001b[0m\u001b[32m                                                               [100%]\u001b[0m\n\u001b[32m\u001b[32m\u001b[1m10 passed\u001b[0m\u001b[32m in 0.74s\u001b[0m\u001b[0m\n", "stderr": "Spreadsheet runtime warmup failed during python startup\nTraceback (most recent call last):\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/patches/warm_spreadsheet_runtime_on_startup.py\", line 26, in warm_spreadsheet_runtime_on_startup\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/spreadsheet_warmup.py\", line 785, in warm_spreadsheet_runtime\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/spreadsheet_warmup.py\", line 718, in _warm_feature_flows\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/spreadsheet_warmup.py\", line 509, in _warm_drawing_and_image_flows\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/generated/interface/models.py\", line 32861, in bring_to_front\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/rpc/remote.py\", line 764, in __call__\n  File \"/tmp/tmp.QlpUkOUI9D/artifact_tool_v2-2.8.66/artifact_tool/rpc/client.py\", line 175, in call\nartifact_tool.rpc.client.RemoteError: Element ordering requires an owning element collection.\n"}`


## Bổ sung thông báo khi không phục hồi được
- Khi hết 45 giây chờ, lỗi TTSMemoryPause nay nêu rõ yêu cầu 2.00 GiB, số lần đo ổn định (3) và dung lượng RAM ở lần đo cuối.
- Checkpoint được giữ lại; không xóa file trung gian.
- Tiến trình chỉ replay một lần khi tác vụ đủ điều kiện; regenerate/review/quality-retry vẫn không tự replay.
