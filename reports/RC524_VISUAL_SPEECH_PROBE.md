# RC524 – Experimental visual speech probe
Optional CLI only. Uses OpenCV FaceDetectorYN and a user-supplied YuNet 2023mar ONNX model; no automatic download, no model bundled, no change to GUI or speaker labels. Official model documentation: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet . Existing optional OpenCV dependency >=4.8 is required. Use the 2023mar model compatible with OpenCV 4.x, not the 2026may OpenCV 5.x model.

Example speech.json: [[1000,4000],[5500,8000]] (milliseconds, video-relative). Prepare windows independently from speech evidence. Run:

    SCAN_SPEAKER_VISUAL.bat "D:\clip.mp4" speech.json "D:\models\face_detection_yunet_2023mar.onnx" visual-report.json --step-ms 500 --limit 1200

Speech windows are merged, sampled and capped across the timeline. Frames are read with OpenCV seek; timestamp discrepancies >150 ms and unreadable frames are reported separately. Detector uses CPU, max long side 640, threshold 0.85, NMS 0.3, top-K 100. Output contains counts and timestamps, source metadata and model SHA256, no portraits or identity embeddings. No-face result is not proof of off-screen speech; no speaker identity inference, no lip sync, no track linking, no TTS assignment. Do not use this evidence to change speaker labels. Approximate seeking may be unreliable for VFR, rotated or unusual video. No actual ONNX inference or Windows GUI verification performed. CLI is opt-in, no effect on existing pipeline. Budgeted samples may miss short events. Future work: validated timestamp decoding, scene-local tracking, active speaker synchronization, audio-only fallback and manual review.

Tests: 19 targeted passed, including six new tests with synthetic detector/reader. Expanded regression timed out after >76% progress, no failure visible in partial log, not a completed regression. compileall passed.
