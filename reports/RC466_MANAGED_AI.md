# RC466 – Managed AI installation (experimental)

This package retains RC466 scene AI and adds a portable managed CPU runtime. It is not RC467 and not a quality-certified release.

## Windows 11 x64
1. Run INSTALL.bat first if .venv is absent.
2. Run INSTALL_AI.bat. Requires internet and approximately 3.03 GB model download plus runtime; keep at least 4 GiB disk free. Files are installed under models/ai and tools/llama.cpp. Rerun after interrupted downloads; SHA-256 validation rejects corrupt files. Runtime is pinned to b13043. No Python dependencies added.
3. Run VERIFY_AI.bat. Checks full model SHA-256, available RAM, loopback readiness and a Vietnamese inference smoke test. This is not a quality benchmark.
4. Open VNVoice, Truyện dài, run offline analysis, enable AI đọc hiểu theo cảnh, set budget 4 for initial trial, click AI tự khởi động và kiểm chứng. The worker starts the local CPU server, runs scene review and stops the process it owns in a finally block. Existing compatible server is reused and not stopped. Other processes on port 8080 are not terminated.
5. Optional START_AI.bat for standalone server: press Enter in its console to stop. No STOP_AI.bat: avoids killing unrelated or recycled PIDs.
6. For quality evaluation use scripts/benchmark_scene_ai.py with a separately started server and independently reviewed gold labels.

Sources: https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/main/Qwen3.5-4B-Q4_K_M.gguf (revision 8d43d97, published SHA-256); https://github.com/ggml-org/llama.cpp/attestations/77309344 (Windows x64 CPU archive SHA-256).

## Verification and limitations
661 RC4xx tests passed (7 new runtime tests); test downloads and server responses are simulated. No Windows executable or real model inference was run here. No measured quality improvement, actual RAM peak, full-suite/GUI/Windows acceptance or full offline bundle. Installation remains a BAT command, not yet a Settings download manager. No embedding, vision or other model installed. Context 8192, one parallel request, max eight threads; minimum available RAM 5 GiB is a conservative preflight threshold, not proof of sufficient memory. Existing external server not terminated. Model installation and AI execution explicitly opt-in. The in-flight HTTP request can take up to its configured timeout before cancellation completes.
