import os, sys
from pathlib import Path
root = Path(sys.executable).resolve().parent
os.environ['VNVOICE_PORTABLE_ROOT'] = str(root)
os.environ['VNVOICE_SHERPA_MODEL_DIR'] = str(root / 'models' / 'sherpa_onnx')
os.environ['VNVOICE_FFMPEG_BIN'] = str(root / 'tools' / 'ffmpeg' / 'bin')
os.environ['PATH'] = str(root / 'tools' / 'ffmpeg' / 'bin') + os.pathsep + os.environ.get('PATH','')
os.environ['HF_HOME'] = str(root / 'models' / 'hf_home')
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_DATASETS_OFFLINE'] = '1'
os.environ['VNVOICE_INSTALL_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['VNVOICE_DATA_DIR'] = str(root / 'data')
(root / 'data').mkdir(exist_ok=True)

# Prefer bundled OCR engine; never require a system PATH installation.
for relative in ("engines/tesseract/tesseract.exe", "tools/tesseract/tesseract.exe"):
    candidate = root / relative
    if candidate.is_file():
        os.environ["VNVOICE_TESSERACT_EXE"] = str(candidate)
        break
