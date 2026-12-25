# RC466 – Scene AI integration (experimental, not quality accepted)

- Optional scene-based loopback AI review, 5,200 source characters per window, up to 12 target turns by default. Hard scene boundaries and overlapping context. Includes weak existing automatic roles and thoughts.
- Two blind requests with different review instructions. Both must agree on name, with exact source citations. This is agreement, NOT independent ground truth; exact quotations do not prove entailment. Manual, external and selected direct roles are protected. Source text and spans unchanged. Existing offline engine remains default.
- Restored UI controls for endpoint, model probe, budget and batch size. Timeout 180 seconds per HTTP request; cancellation between requests, not during a blocking request. No automatic model download or launch. No persistent scene checkpoint, shared lifecycle or cross-chapter semantic memory yet.
- Benchmark CLI compares offline and local model, accepts optional independently annotated offsets. Coverage is not accuracy.
- Tested with simulated model responses; no GGUF/runtime available here. No measured inference quality or CPU/RAM; no Windows/DPI GUI acceptance. This is a testable integration package, not completed RC466 scope.

## Windows setup (manual)
1. Obtain a CPU Windows llama.cpp release from https://github.com/ggml-org/llama.cpp/releases and a compatible Qwen3.5-4B GGUF Q4_K_M from https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF. Use a runtime version supporting that architecture. Vision projector not needed for text.
2. In PowerShell inside the extracted runtime directory, run (replace model path):
   ` .\llama-server.exe -m "D:\models\Qwen3.5-4B-Q4_K_M.gguf" -ngl 0 -c 8192 --host 127.0.0.1 --port 8080 -np 1 `
3. Run VNVoice as usual. Open Truyện dài, analyze offline first, enable AI đọc hiểu theo cảnh, probe models, choose model and click Đọc hiểu & kiểm chứng. Start with one or two scenes (budget 4) before a full chapter. Review proposals before saving. Endpoint must be loopback.
4. CLI: ` .\.venv\Scripts\python.exe scripts\benchmark_scene_ai.py source.txt --model "MODEL_ID" --budget 20 --output result.json ` (use ID returned by model probe). Optional `--gold gold.json` with independently verified start/end character offsets and speaker labels. Runtime compatibility and real inference still need verification.
