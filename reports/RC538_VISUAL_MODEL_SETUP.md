# RC538 – Visual Model Setup & Verification

RC537 did not provide a dedicated installation command for YuNet/Light-ASD. RC538 adds optional INSTALL_VISUAL_SPEAKER.bat and VERIFY_VISUAL_SPEAKER.bat. Run INSTALL.bat first to prepare the shared Python 3.11 CPU environment. Git and internet access are required for the optional installer. No automatic download at startup or changes to INSTALL_ALL.

```powershell
.\INSTALL_VISUAL_SPEAKER.bat
.\VERIFY_VISUAL_SPEAKER.bat
.\VERIFY_VISUAL_SPEAKER.bat --smoke
```

The installer preserves existing package versions using constraints, installs missing OpenCV 4.x and python_speech_features 0.6 only, and refuses a CUDA PyTorch build. It requires CPU torch already installed. Uses pip if present, otherwise uv pip. A dependency conflict fails instead of intentionally upgrading existing packages. YuNet is downloaded from the official OpenCV Hugging Face mirror at a fixed revision with published SHA256; incomplete or wrong-hash data is not published. The official Light-ASD repository is shallow-cloned into a temporary directory, validates model/Model.py and weight/finetuning_TalkSet.model, rejects an LFS pointer, then moves into place. Existing incomplete files are not overwritten. The upstream repository is not revision-pinned; its weight hash is reported locally, not compared to a published reference. Inspect upstream code and license before executing --smoke or using the GUI. No model files are bundled.

Default paths: models/visual_speaker/face_detection_yunet_2023mar.onnx; tools/Light-ASD; tools/Light-ASD/weight/finetuning_TalkSet.model. GUI suggests these when saved paths are unavailable; explicit user confirmation remains mandatory. VERIFY without --smoke loads YuNet and runs a blank image; --smoke additionally executes trusted local ASD model code and checks 40 finite CPU scores on synthetic data. Neither establishes real-video accuracy. SFace not added. No role or TTS assignment changes.

Sources: https://huggingface.co/opencv/opencv_zoo/blob/d4938dfc9d4ec5d098bfa33e98b3f3345a236586/models/face_detection_yunet/face_detection_yunet_2023mar.onnx ; https://github.com/Junhua-Liao/Light-ASD

Tests: mock network and git clone; no actual model download, Windows BAT execution, dependency resolution, GUI or real model forward verified in this environment. Source ZIP only. The full test suite was not run.
