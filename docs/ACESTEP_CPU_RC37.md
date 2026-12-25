# ACE-Step 1.5 CPU feasibility — experimental, not bundled
Official project: https://github.com/ace-step/ACE-Step-1.5
Inference reference: https://ace-step.github.io/ACE-Step-1.5/en/INFERENCE
Use the official installation instructions for an independent ACE-Step repository/environment. Do not install its dependencies in VNVoice .venv. Install psutil and soundfile in the ACE environment if absent. Model downloads may be large; this script does not install models automatically. The upstream API may change; record the checked-out commit with git rev-parse HEAD.

Close VNVoice and other heavy programs. Verify CPU torch in ACE environment, and at least 8 GiB available RAM (a conservative preflight, not a guarantee). Run:
```
.\BENCHMARK_ACESTEP_CPU.bat "G:\ACE-Step-1.5" "G:\ACE-Step-1.5\.venv\Scripts\python.exe" --duration 15
.\BENCHMARK_ACESTEP_CPU.bat "G:\ACE-Step-1.5" "G:\ACE-Step-1.5\.venv\Scripts\python.exe" --duration 30
.\BENCHMARK_ACESTEP_CPU.bat "G:\ACE-Step-1.5" "G:\ACE-Step-1.5\.venv\Scripts\python.exe" --duration 15 --song
```
Run 30-second song only if earlier runs are satisfactory. Each run records sampled process RSS (not total system commit or child processes), loading and generation wall times, actual duration, sample rate and RTF. Listen for clipping, intelligibility, Vietnamese pronunciation, continuity, music/lyrics match. Check Task Manager memory/commit and paging. Suggested acceptance: no OOM, no sustained paging, usable output duration within 2s, subjective quality acceptable, and runtime acceptable to user. No real model run conducted in build environment (5.8 GiB RAM; no ACE environment or checkpoints). No claimed throughput. The script uses documented Python API with device=cpu, turbo, batch=1, LM disabled; this integration has not been tested against an installed upstream runtime. A failure report is written for Python exceptions, not guaranteed on OS termination. No hard memory limit. Ctrl+C to stop.
