"""Resolve local Tesseract OCR without requiring the user to edit PATH."""
from __future__ import annotations
import os
import shutil
import subprocess
from pathlib import Path

def candidates(root=None, configured=None, environ=None):
    env = os.environ if environ is None else environ
    base = Path(root or env.get("VNVOICE_PORTABLE_ROOT") or Path(__file__).resolve().parents[2])
    paths = [
        configured, env.get("VNVOICE_TESSERACT_EXE"), env.get("VNVOICE_TESSERACT"),
        base / "engines/tesseract/tesseract.exe",
        base.parent / "engines/tesseract/tesseract.exe",
        base / "tools/tesseract/tesseract.exe",
        Path(env.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR/tesseract.exe",
        Path(env.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Tesseract-OCR/tesseract.exe",
        Path(env.get("LOCALAPPDATA", str(base / "missing"))) / "Programs/Tesseract-OCR/tesseract.exe",
        shutil.which("tesseract", path=env.get("PATH")),
    ]
    seen = set()
    for item in paths:
        if not item: continue
        path = Path(item)
        key = str(path).casefold()
        if key not in seen:
            seen.add(key)
            yield path

def resolve_tesseract(*, root=None, configured=None, environ=None, required_languages=("chi_sim", "eng")):
    errors = []
    for exe in candidates(root=root, configured=configured, environ=environ):
        if not exe.is_file(): continue
        try:
            proc = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if proc.returncode: raise RuntimeError(proc.stderr.strip() or "version check failed")
            if not required_languages: return str(exe)
            proc = subprocess.run([str(exe), "--list-langs"], capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if proc.returncode: raise RuntimeError(proc.stderr.strip() or "language check failed")
            langs = {line.strip() for line in proc.stdout.splitlines() if line.strip()}
            missing = set(required_languages) - langs
            if missing:
                errors.append(f"{exe}: thiếu dữ liệu ngôn ngữ {', '.join(sorted(missing))}")
                continue
            return str(exe)
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
            errors.append(f"{exe}: {exc}")
    raise RuntimeError(
        "Không tìm thấy Tesseract OCR hợp lệ với gói ngôn ngữ "
        + ", ".join(required_languages)
        + ". Cài Tesseract cùng chi_sim/eng, hoặc đặt tại engines\\tesseract\\tesseract.exe, "
          "hoặc cấu hình VNVOICE_TESSERACT_EXE. "
        + ("Chi tiết: " + " | ".join(errors[-3:]) if errors else "")
    )

from functools import lru_cache

@lru_cache(maxsize=16)
def _validated(languages, root, configured, env_key):
    return resolve_tesseract(root=root, configured=configured, required_languages=tuple(x for x in languages.split("+") if x))

def configure_pytesseract(*, languages="chi_sim+eng", root=None, configured=None):
    import pytesseract
    exe = _validated(languages, root, configured, tuple(os.environ.get(k) for k in ("PATH","VNVOICE_TESSERACT_EXE","TESSDATA_PREFIX")))
    pytesseract.pytesseract.tesseract_cmd = exe
    return exe
