"""Offline-only preflight checks. No model downloads or network access."""
from __future__ import annotations
from pathlib import Path
import argparse, json, os, sys, importlib.util, shutil

REQUIRED = ("model.bin", "config.json", "tokenizer.json")

def check_whisper(root: Path, name: str):
    folder = root / "models" / "whisper" / name
    missing = [f for f in REQUIRED if not (folder / f).is_file() or (folder / f).stat().st_size == 0]
    return {"name":name,"ready":not missing,"missing":missing,"path":str(folder)}

def report(root: Path, *, strict=False):
    root=root.resolve()
    models = [check_whisper(root,n) for n in ("tiny","base","small","medium","large-v3-turbo","large-v3")]
    packages = {n: importlib.util.find_spec(n) is not None for n in ("PySide6","faster_whisper","vieneu","sherpa_onnx")}
    ffmpeg = next((str(p) for p in (root.parent/"tools/ffmpeg/bin/ffmpeg.exe",root/"tools/ffmpeg/bin/ffmpeg.exe") if p.is_file()),None) or shutil.which("ffmpeg")
    ffprobe = next((str(p) for p in (root.parent/"tools/ffmpeg/bin/ffprobe.exe",root/"tools/ffmpeg/bin/ffprobe.exe") if p.is_file()),None) or shutil.which("ffprobe")
    errors=[]
    if not all(packages.values()): errors.append("Missing Python dependencies")
    if not ffmpeg or not ffprobe: errors.append("FFmpeg or FFprobe unavailable")
    if not any(x["ready"] for x in models): errors.append("No complete Whisper model")
    if strict:
        from .sherpa_speaker import model_files
        if not all(p.is_file() and p.stat().st_size for p in model_files(root/"models/sherpa_onnx")): errors.append("Sherpa ONNX models missing")
    return {"root":str(root),"packages":packages,"ffmpeg":ffmpeg,"ffprobe":ffprobe,"whisper":models,"errors":errors,"status":"PASS" if not errors else "INCOMPLETE", "scope":"File and import-presence checks only; not a Windows clean-room or AI inference certification"}

def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path.cwd())
    parser.add_argument("--output",type=Path)
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args(argv)
    data=report(args.root,strict=args.strict)
    content=json.dumps(data,ensure_ascii=False,indent=2)
    print(content)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(content,encoding="utf-8")
    return 0 if not data["errors"] else 2
if __name__ == "__main__": raise SystemExit(main())
