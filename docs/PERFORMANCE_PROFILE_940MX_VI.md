# Hồ sơ hiệu năng thực tế – RAM 8 GB / GeForce 940MX 4 GB DDR3

## Mục tiêu

Ưu tiên tác vụ chạy ổn định, ít nạp model lặp lại, không làm cạn RAM/VRAM. Đây là hồ sơ thận trọng cho GPU mobile đời cũ; không mặc định mọi backend nhìn thấy CUDA đều nhanh hơn CPU.

## Phát hiện quan trọng đã sửa trong RC3

Trước RC3, `region_model_cache._asr_backend()` chỉ kiểm tra `get_cuda_device_count()`, rồi luôn yêu cầu CUDA `int8_float16`. Trên máy mục tiêu, CTranslate2 báo:

- CUDA device count: `1`
- CUDA supported compute types: `{'float32'}`

Vì vậy cấu hình CUDA được chọn trước đó không nằm trong tập compute type đã công bố. RC3 kiểm tra `get_supported_compute_types('cuda')` trước khi chọn:

| Chế độ | Compute types GPU | Lựa chọn |
|---|---|---|
| `auto` | chỉ `float32` | CPU / `int8` |
| `auto` | có `int8_float16` | CUDA / `int8_float16` |
| `auto` | có `float16` nhưng không có `int8_float16` | CUDA / `float16` |
| `auto` | chỉ có `int8` ngoài `float32` | CUDA / `int8` |
| `cuda` | chỉ `float32` | CUDA / `float32` (chủ động yêu cầu) |
| `cpu` | bất kỳ | CPU / `int8`, không dò CUDA |

Chế độ `auto` ưu tiên CPU/int8 khi GPU chỉ hỗ trợ float32 vì đây là lựa chọn ít rủi ro hơn cho 940MX 4 GB DDR3; điều đó không chứng minh CPU luôn nhanh hơn. Nếu muốn so sánh CUDA float32, đặt `VNVOICE_ASR_DEVICE=cuda`, đo cùng một file và so sánh thời gian, RAM, VRAM, độ đầy đủ transcript. Chỉ giữ cấu hình CUDA nếu kết quả thực tế tốt hơn và ổn định.

## Chính sách từng pipeline

| Pipeline | Chính sách RC3 / khuyến nghị |
|---|---|
| RAM | Dùng resource admission hiện có; giảm ngân sách CPU khi RAM khả dụng dưới 4 GiB; chỉ một model scope foreground. Không nạp đồng thời nhiều model lớn. |
| VRAM | Không coi `CUDA device count > 0` là đủ. Đọc compute types và VRAM đang dùng qua `nvidia-smi`; không ép nhiều model lên 4 GB VRAM. |
| TTS | VieNeu ONNX/CPU có chủ đích; giữ chunk/checkpoint và giới hạn RAM hiện tại. Không chuyển TTS sang CUDA hoặc đổi precision để lấy tốc độ khi chưa có benchmark chất lượng. |
| ASR | Auto chọn compute type được hỗ trợ; trên GPU float32-only chọn CPU/int8. CUDA float32 chỉ là chế độ thử có chủ đích. |
| OCR | ONNX Runtime hiện chỉ có `CPUExecutionProvider` trên máy mục tiêu, vì vậy RapidOCR chạy CPU. Không bật `VNVOICE_OCR_DEVICE=cuda` cho tới khi provider CUDA thực sự xuất hiện. |
| Video | Giữ queue khung hình có giới hạn, proxy 360/540/720p và ngân sách CPU. Danh sách encoder NVENC trong FFmpeg chỉ là ứng viên; RC3 không tự ép NVENC nếu chưa qua encode test thực tế. |

## Thiết lập đề xuất ban đầu

Mở PowerShell trong thư mục VNVoice:

```powershell
$env:VNVOICE_ASR_DEVICE = 'auto'
$env:VNVOICE_OCR_DEVICE = 'auto'
uv run vnvoice
```

Để thử riêng ASR CUDA float32 (không dùng đồng thời với tác vụ nặng khác):

```powershell
$env:VNVOICE_ASR_DEVICE = 'cuda'
uv run vnvoice
```

Trở về tự động:

```powershell
Remove-Item Env:VNVOICE_ASR_DEVICE -ErrorAction SilentlyContinue
```

Không đặt `VNVOICE_OCR_DEVICE=cuda` trên cấu hình hiện tại vì ONNX Runtime chưa có `CUDAExecutionProvider`.

## Thu thập chẩn đoán trước khi benchmark

Chạy `scripts/DIAG_PERFORMANCE_940MX.bat`. Báo cáo chỉ gồm phiên bản/backend, số liệu RAM/VRAM và danh sách encoder; không thu thập nội dung văn bản, âm thanh, đường dẫn model hay dữ liệu dự án.

Để benchmark có ý nghĩa:

1. Dùng cùng một file nguồn và cùng thiết lập chất lượng.
2. Chạy mỗi cấu hình ít nhất 3 lần; bỏ lần đầu nếu đó là lần nạp model.
3. Ghi thời gian, RAM khả dụng thấp nhất, VRAM cao nhất, số lần model load và kết quả chất lượng.
4. So sánh `auto` với `cuda` riêng cho ASR. Không so sánh hai file đầu vào khác nhau.
5. Với video, kiểm tra đầu ra phát được, đồng bộ âm thanh, độ phân giải và màu; không chỉ so FPS.

## Giới hạn xác minh

Môi trường đóng gói RC3 không phải laptop Windows 940MX, không có driver/NVENC thực tế và không chứa dữ liệu benchmark người dùng. Vì vậy RC3 xác minh logic lựa chọn backend bằng unit test, không tuyên bố đã đo được tốc độ ASR/TTS/OCR/video hoặc mức tăng FPS trên laptop. Kết quả benchmark thật phải được thu trên máy đích.
