from pathlib import Path
import os

APP_NAME = "VNVoice"
DATA_DIR = Path(os.environ["VNVOICE_DATA_DIR"]) if os.environ.get("VNVOICE_DATA_DIR") else Path(os.getenv("LOCALAPPDATA", Path.home())) / APP_NAME
VOICE_DIR = DATA_DIR / "voices"
PROJECT_DIR = DATA_DIR / "projects"
EXPORT_DIR = DATA_DIR / "exports"
LOG_DIR = DATA_DIR / "logs"
DB_PATH = DATA_DIR / "vnvoice.db"

def ensure_dirs():
    for directory in (DATA_DIR, VOICE_DIR, PROJECT_DIR, EXPORT_DIR, LOG_DIR):
        directory.mkdir(parents=True, exist_ok=True)


if os.getenv("VNVOICE_NO_IMPORT_MKDIR") != "1":
    ensure_dirs()

API_HOST = os.getenv("VNVOICE_API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("VNVOICE_API_PORT", "8000"))
