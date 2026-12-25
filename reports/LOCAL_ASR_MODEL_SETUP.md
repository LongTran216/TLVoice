# Local ASR Model Setup — 18.0.6rc14
Base: 18.0.6rc13 Completion Update.

- Explicit opt-in downloads from official Sherpa-ONNX releases: Paraformer zh small 2024-03-09 and SenseVoice INT8 2024-07-17. No startup networking.
- HTTP Range resume only when server provides matching strong ETag, validated Content-Range. Otherwise restart. Cancellation preserves partial file. Socket timeout 30 seconds.
- Extract only two regular files under expected release directory; no arbitrary archive paths. Probe in isolated Python process before replacing incomplete/old model. Silence inference tests runtime compatibility, not accuracy. Existing installed model checked offline; `--repair` explicitly downloads again. Local SHA-256 record is NOT a publisher signature or pinned upstream checksum.
- GUI ASR group: Tải / kiểm tra Paraformer, SenseVoice. Main and verifier options gated by file availability/language; file availability is not proof of inference. Source installation only for probe; frozen EXE must use models prepared prior to packaging.
- `INSTALL_ASR.bat --model all`; `INSTALL_ASR.bat --model all --offline`; `INSTALL_ASR.bat --model sensevoice --repair`. Portable build optional `-IncludeLocalASR` (combine with `-SkipModelDownload` to verify offline).
- 44 targeted pytest checks passed, including synthetic archives, simulated HTTP responses and mocked inference. compileall passed. Real downloads, actual ONNX inference, full regression, Windows/PySide6 and portable build not run; no Sherpa-ONNX or PySide6 installed here. No accuracy or forced alignment improvement claimed. Other backlog preserved.
