# RC543 – Visual Runtime Compatibility

Reported Windows environment: OpenCV 5.1.0.95, NumPy 2.4.6; both face API classes exist, but RC542 rejected the major version. RC543 replaces the whitelist with callable factory and CPU backend checks, including SFace preflight when requested. Existing compatible OpenCV is retained; missing OpenCV still uses the conservative 4.x installation constraint. Existing dependencies remain constrained. No automatic uninstall or downgrade.

Commands:
- `VERIFY_VISUAL_SPEAKER.bat --sface --diagnose` (read-only, no model download; reports interpreter, cv2 path, package versions, duplicate distributions and API availability; not proof of inference compatibility).
- `INSTALL_VISUAL_SPEAKER.bat --sface`
- `VERIFY_VISUAL_SPEAKER.bat --sface --smoke`

YuNet and SFace synthetic inference checks run with installed model files; Light-ASD smoke remains explicit. This release has not been tested with real models or OpenCV 5.1 on Windows. Risk-adaptive scheduling and unified automatic diarization are unchanged from RC542 and remain outstanding. No new model required.
