# RC527 – Experimental Active Speaker CPU

Derived from RC526. Dense motion mode decodes sequentially within bursts, seeking across gaps and after unavailable decoder state. Keeps two decoder frames, caps forward reads to 64 per sample, rejects non-monotonic decoder timestamps. Adds decoder_stats. Existing sparse scan modes remain unchanged.

Opt-in Light-ASD CPU adapter: standalone CLI accepts --asd-repo and --asd-weights pointing to trusted local official CVPR 2023 Light-ASD code and checkpoint. No automatic download or upstream code bundled. Official source: https://github.com/Junhua-Liao/Light-ASD (Liao et al., CVPR 2023). Avoids upstream CUDA training wrapper; initializes ASD_Model and its linear head on CPU, strictly loads required model and lossAV.FC weights with weights_only=True, records hash of loaded bytes. Requires CPU PyTorch with weights_only support and optional python_speech_features. Uses nominal 25 FPS, 112x112 grayscale box crops (approximate, not upstream crop pipeline), 16 kHz int16 PCM, 13 MFCC coefficients, 25ms window, 10ms hop, 4T feature rows with bounded wrap padding following upstream training preprocessing. Exact upstream preprocessing parity not established.

Only complete 40-frame, 1.6s tracks, timestamp error <=10ms, exact 25600 PCM samples accepted. Crowds above 8 faces per frame not scored. Default 24 track calls, configurable 1–100. No scores after budget exhaustion. No crop or PCM persistence. Schema 4 reports raw positive-class logits, not probabilities, names or person IDs. No automatic role change. Missing face/audio/incomplete track is insufficient evidence, not a negative speaker label. Existing Sherpa and TTS unchanged. Cooperative stop between calls, not during native inference. No GUI integration.

PowerShell from VNVoice directory (opt-in only; inspect trusted upstream code first):
```
git clone https://github.com/Junhua-Liao/Light-ASD.git tools/Light-ASD
.\.venv\Scripts\python.exe -m pip install python_speech_features==0.6
Get-ChildItem .\tools\Light-ASD\weight\*.model
```
Use a checkpoint from official weight folder; replace PATH_TO_CHECKPOINT with actual path. Keep YuNet and speech.json intervals in milliseconds:
```
.\SCAN_SPEAKER_VISUAL.bat "D:\clip.mp4" speech.json "D:\models\face_detection_yunet_2023mar.onnx" visual-report.json --motion --step-ms 40 --asd-repo .\tools\Light-ASD --asd-weights "PATH_TO_CHECKPOINT" --asd-limit 24
```
Do not use untrusted repositories or weights. Model files not shipped. No dependency changes for normal VNVoice use.

Limitations: actual upstream weights, real MFCC package and real YuNet not available in build environment. Synthetic CPU model, fake MFCC, mock detectors, real FFmpeg/OpenCV synthetic clip tests only. No real ASD accuracy, CPU speed, RAM, off-screen detection, stream origin offsets, VFR files, Windows UI or full suite benchmark. Raw scores not for automatic assignment; dubbing/phone/overlap can yield false positives. Next: actual-model benchmark and audio/visual origin alignment validation before role fusion or GUI enablement.
