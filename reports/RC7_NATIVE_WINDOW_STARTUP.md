# RC7 native window / startup and workflow audit — 18.0.5rc12

## Findings and changes
- RUN.bat previously used console python.exe. Added START_VNVOICE.vbs launching pythonw.exe directly (normal GUI window mode, no cmd), with a missing-runtime diagnostic. RUN.bat remains a console diagnostic path and uses the same bootstrap. Windows Script Host must be enabled for the VBS route.
- run_vnvoice.py now records startup and task exceptions to LOCALAPPDATA/VNVoice/logs/startup.log (rotating, 2 MB + 3 backups). Pythonw missing stdout/stderr are supplied with devnull streams; third-party direct console output is not captured. The bootstrap reports startup exceptions via native Windows message box. Direct `python -m vnvoice.main` bypasses this bootstrap.
- MainWindow previously clamped client geometry to work area without native frame margins. Fit client geometry with frame margins, check before/after show and after monitor/work-area/window-state changes, reduce explicit minimum size if logical work area is small, add Ctrl+Shift+F10 recovery shortcut. Preserve native window controls and maximized/fullscreen/minimized states. Actual Win32 decoration timing/DPI not reproduced on Linux.
- Added CREATE_NO_WINDOW to 16 direct subprocess calls missing it across media probe, visual inspector, encoder, removal, CLI and training modules. Existing subprocess flags preserved. AST guard covers 52 direct subprocess calls in src/vnvoice, not subprocesses internal to third-party SDKs.
- Fixed stale native title version. Worker exceptions and task callback errors now logged.

## Workflow audit and remaining gates
| Stage | Review / current status |
|---|---|
| Startup / environment | Source launcher, FFmpeg process flags and native frame guard improved; verify Windows, VBS availability, PySide6/DPI. |
| Task queue / progress / cancellation | Existing serial QThread queue, callbacks, cancel token, standalone durable TaskRunner retained; GUI-wide durable queue/worker isolation remains open. |
| TTS / audiobook / clone | Existing engines and chunk checkpoints retained; real VieNeu inference, pronunciation, quality and cancellation acceptance pending. |
| ASR / OCR | Existing precision timing, recovery, Tesseract TSV flags retained; real Chinese video, PTS initial scan and acoustic alignment outstanding. |
| Speaker | Existing Sherpa/VAD/classifier/locks retained; calibration, actual models, DER and music suppression pending. |
| Translation | HY-MT/Gemini retained; actual inference, quality and cancellation/resume acceptance pending. |
| Timeline / editor / preview | Existing source selection isolation retained; all-tab Qt/DPI, full Inspector and live playback synchronization pending. |
| Removal / render / audio | Existing multi-ROI schedule, interpolation, FFmpeg export and offline mixer retained; automatic ROI tracking, restoration quality and realtime mixer pending. |
| Install / portable | No dependency changes or downloads. Windows clean install and offline portable acceptance, dependency lock pending. |

## Verification
- 8 targeted tests passed (4 existing workspace tests, 4 new native geometry/process guard tests).
- Full pytest on Linux: **568 passed, 1 skipped in 31.81s**, exit 0.
- Python compileall passed before final packaging. PySide6 not installed in current environment; no Windows native GUI, VBS execution, model inference or portable release validation. Not complete RC7 acceptance. All earlier backlog retained.
