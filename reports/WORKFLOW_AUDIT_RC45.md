# RC45 — Workflow Reliability & Safe Cancellation

Nền: 18.0.6rc44. Không thêm dependency, không thay model mặc định, giữ giao diện Studio thống nhất và gradient RC44. Đây là bản củng cố quy trình, không phải nghiệm thu toàn diện trên Windows.

## Rà soát luồng xử lý

| Tác vụ | Luồng hiện hữu và rủi ro | RC45 / tồn đọng |
|---|---|---|
| TTS dài | pipeline.py chia đoạn 500–900 ký tự, checkpoint theo text/voice/ref, xác thực WAV, ghép rồi xuất atomic | Dừng trong ghép PCM/FFmpeg; manifest paused khi hủy. Native inference vẫn chỉ dừng ở điểm an toàn. |
| Lồng tiếng | subtitle_dubbing.py tổng hợp từng cue, đo độ dài, fit tempo, phục hồi câu, kiểm tra tràn và render | Giữ nguyên cơ chế RC44; chưa đo độ lệch lời thật. |
| ASR | subtitle_ai.py / adaptive_asr.py: chuẩn hóa audio, nhận dạng, retry đoạn nghi vấn với cùng model, căn thời gian | Hủy retry không bị báo lỗi thông thường; cập nhật tiến độ kiểm tra cả ứng viên bị loại. WER/CER chưa đo. |
| Phân vai | speaker_diarization.py: FFmpeg, worker Sherpa riêng, kiểm soát timeout/hủy, gán cue | Không thay ngưỡng khi chưa có mẫu thực; DER và giới tính cần kiểm thử. |
| Dịch | local_translation.py: route, readiness, checkpoint theo model/cue/ngữ cảnh, glossary, retry có giới hạn | Giữ nguyên engine, cần benchmark bản dịch và quota Gemini. |
| OCR PDF | ocr_tools.py: Poppler render từng trang, Tesseract, timeout và kiểm tra nguồn | Giữ nguyên; chưa resume từng trang. |
| Xóa phụ đề | balanced_subtitle_removal.py: ROI, lấy mẫu, OCR, inpaint, xác thực output | Giữ nguyên; cần benchmark CPU và chất lượng hình thực. |
| Audiobook | book_jobs.py: chia chương, gọi TTS checkpoint, manifest | Kiểm tra dấu vân tay nguồn trước/sau từng chương, paused khi hủy ghép. |
| Audio Studio | audio_tools.py/music_post.py: ghép, normalize, transcode, cắt/gain/fade | Hủy cooperative, FFmpeg terminate/kill, kiểm tra nguồn và đích atomic; nối nút Dừng vào GUI. |
| Mixer | audio_mixer.py/video_mixer.py: trộn gain/duck/fade, loudness, xuất video | Giữ nguyên, cần nghe thử và so sánh clipping. |
| Tạo nhạc | native_music.py: kiểm tra SHA, RAM, worker ACE-Step CPU, log, WAV metrics | Phân biệt hủy với lỗi, kiểm tra hủy trước công nhận đầu ra; chưa chạy suy luận native. |
| Xuất video | smart_video_encoder.py: probe, chọn codec, encode mẫu; video_tools.py render và validate | Hủy encode mẫu được phân loại đúng; chưa benchmark Windows. |
| Hàng đợi | TaskRunner/JobStore riêng; GUI queue và audit gui_task_scope | TaskRunner lưu hủy queued/running và giữ checkpoint, đồng bộ trong một runner. GUI vẫn không tự phát lại hàng đợi sau restart; cross-process race chưa nghiệm thu. |
| Giao diện | main.py: workspace RC44, Qt worker | Giữ nguyên bố cục/gradient; nối cancel cho 4 tác vụ audio. Không xác nhận DPI, Qt Windows. |

## Kiểm thử
- 66 test trọng điểm pass trên Python 3.13/Linux, gồm 5 test mới về hủy và bảo vệ output.
- Full suite thử chạy nhưng bị ngắt trước hoàn tất, không công bố số pass toàn suite.
- Máy đích yêu cầu Python 3.11/Windows 11, RAM 16 GB, model và Qt thật; chưa nghiệm thu ở đây.
- Stem Separation vẫn chưa triển khai. Không tuyên bố bản portable offline đầy đủ; ZIP này là mã nguồn.

## Nghiệm thu máy đích
Chạy VERIFY.bat, VERIFY_WORKSPACE.bat, VERIFY_MUSIC.bat; kiểm tra dừng ghép/chuyển đổi dài, giữ file đích cũ; dừng ASR retry; thử audiobook đổi nguồn trong khi xử lý; render/lồng tiếng trên video thực; benchmark nhạc 15 giây trước khi tăng thời lượng. Không xóa môi trường hoặc model cũ trước khi nghiệm thu.
