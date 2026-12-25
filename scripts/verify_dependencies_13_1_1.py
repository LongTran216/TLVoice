"""Dependency checks only. Model availability and inference are separate."""
import importlib.util
import sys
from importlib.metadata import version, PackageNotFoundError
packages = {'PySide6':'PySide6','faster-whisper':'faster_whisper','sherpa-onnx':'sherpa_onnx','stable-ts':'stable_whisper','vieneu':'vieneu'}
failed=[]
print('Python:',sys.executable)
for dist,mod in packages.items():
    try:
        v=version(dist)
    except PackageNotFoundError:
        v=None
    try:
        spec=importlib.util.find_spec(mod)
    except (ImportError,ValueError,ModuleNotFoundError):
        spec=None
    ok=v is not None and spec is not None
    print(f'{dist:18} {v or "MISSING":18} {"FOUND" if ok else "MISSING"}')
    if not ok: failed.append(dist)
if failed:
    print('Missing:',', '.join(failed))
    sys.exit(1)
print('Dependency presence OK. Model weights and runtime inference NOT tested.')
