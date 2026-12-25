"""Safe path helpers used by every export workflow."""
from pathlib import Path

AUDIO_SUFFIXES = {".wav", ".mp3", ".flac", ".m4a", ".ogg"}

def output_path(value: str | Path, suffix: str = ".wav", *, create_parent: bool = True) -> Path:
    raw = str(value or "").strip().strip('"').strip()
    if not raw:
        raise ValueError("Vui lòng nhập đường dẫn và tên file đầu ra.")
    path = Path(raw).expanduser()
    if path.exists() and path.is_dir():
        path = path / f"output{suffix}"
    elif not path.suffix:
        path = path.with_suffix(suffix)
    elif path.suffix.lower() != suffix.lower():
        # The operation determines the real file format; normalize mismatched extensions.
        path = path.with_suffix(suffix)
    if create_parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path

def audio_input_path(value: str | Path) -> Path:
    path = Path(str(value).strip().strip('"'))
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh: {path}")
    if path.suffix.lower() not in AUDIO_SUFFIXES:
        raise ValueError(f"Định dạng âm thanh chưa hỗ trợ: {path.suffix or '(không có đuôi)'}")
    return path
