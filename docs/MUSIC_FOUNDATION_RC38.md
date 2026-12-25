# RC38 — Theme Editor & Music Foundation

## Windows CPU-only
Keep existing `.venv`, models, tools and data. Update source, run VERIFY.bat and VERIFY_WORKSPACE.bat.
Studio âm thanh now contains Mixer & Mastering, Thư viện nhạc, AI Music. Tác vụ contains Hàng đợi and Dự án & lịch sử. No database deletion or migration. Color editor: click the swatch or edit hex, mini preview updates for valid contrast-safe palette, OK applies draft; save settings to persist.

## Optional ACE-Step
1. `INSTALL_MUSIC.bat` downloads official GitHub main branch source via existing verified HTTPS downloader, validates zip paths and stages extraction to `tools/ACE-Step-1.5`. No Git/uv required. Optional existing source directory argument. A local SHA256 records archive identity, not upstream signature. Existing source is never overwritten. Upstream main is mutable; source download does not guarantee API compatibility.
2. `VERIFY_MUSIC.bat` checks direct active requirements from upstream pyproject and CPU torch, writes `reports/music_compatibility.json`. It does not install dependencies or alter `.venv`. CUDA pins or missing/incompatible libraries block. This is a conservative metadata gate, not a full transitive solver or inference test.
3. Only if compatible and models already provisioned, `BENCHMARK_MUSIC_SHARED.bat --duration 15` or `--duration 30 --song` launches a worker. Optionally pass an existing ACE source folder. Legacy two-path benchmark remains for separately prepared CPU interpreter. Upstream model initialization may need network access. No automatic model installation, dependency resolution, repair, or separate venv creation implemented. Do not run upstream uv sync in VNVoice venv.
4. GUI: Studio âm thanh > AI Music > select source > Kiểm tra tương thích > Chạy benchmark CPU. The GUI uses the existing task queue, subprocess cancellation and saves output under VNVoice project data/reports. CLI output under application reports. Audio files can be imported into Thư viện nhạc and played; GUI-generated audio appears after refreshing. Close heavy programs before benchmarking; at least 8 GiB available RAM is required but not a guarantee.

## Unverified
No PySide6 or ACE model inference on build host. No Windows run, no true throughput/quality measurements, no portable packaging acceptance. Dependency compatibility not established on user's machine. SongGeneration remains experimental until successful model trials. Keep previous backlog and RC39+ roadmap.
