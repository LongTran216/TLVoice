"""Offline, read-only application quality checks. Does not load AI models."""
from __future__ import annotations
import argparse
import ast
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from . import __version__ as VERSION
REQUIRED_MODULES = ("main", "engine", "pipeline", "job_manager", "subtitle_quality", "subtitle_removal", "workspace_core", "preferences", "db")
OPTIONAL_MODULES = ("PySide6", "soundfile", "numpy", "faster_whisper", "vieneu")

def inspect_installation(root: Path | None = None) -> dict:
    root = Path(root) if root is not None else Path(__file__).resolve().parent
    modules = {}
    for name in REQUIRED_MODULES:
        path = root / (name + ".py")
        if not path.is_file():
            modules[name] = "missing"
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            modules[name] = "ok"
        except (SyntaxError, UnicodeError, OSError) as exc:
            modules[name] = f"invalid: {exc}"
    binaries = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe")}
    libraries = {name: importlib.util.find_spec(name) is not None for name in OPTIONAL_MODULES}
    errors = [name for name, result in modules.items() if result != "ok"]
    if bool(binaries["ffmpeg"]) != bool(binaries["ffprobe"]):
        errors.append("ffmpeg/ffprobe mismatch")
    return {"version": VERSION, "python": sys.version.split()[0], "modules": modules,
            "tools": binaries, "optional_libraries": libraries,
            "errors": errors, "ok": not errors}

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"VNVoice {VERSION} offline quality audit")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    report = inspect_installation()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"VNVoice Studio {report['version']} · Offline Quality Audit")
        for name, result in report["modules"].items():
            print(f"  {name}: {result}")
        for name, path in report["tools"].items():
            print(f"  {name}: {path or 'not found'}")
        print("  optional:", ", ".join(f"{k}={'yes' if v else 'no'}" for k,v in report["optional_libraries"].items()))
        print("PASS" if report["ok"] else "FAIL: " + ", ".join(report["errors"]))
    return 0 if report["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
