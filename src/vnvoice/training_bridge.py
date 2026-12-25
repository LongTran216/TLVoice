"""Optional training integration via an explicit user-supplied external command.

VieNeu ONNX inference is not a fine-tuning backend. No training is claimed here.
"""
import json, subprocess
from pathlib import Path

def validate_manifest(path):
    import csv
    p=Path(path)
    if not p.is_file():raise FileNotFoundError(str(p))
    with p.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    errors=[]
    for i,row in enumerate(rows,2):
        audio=Path(row.get('audio',''))
        transcript=Path(row.get('transcript',''))
        if not audio.is_file():errors.append(f'Dòng {i}: thiếu audio')
        if not transcript.is_file():errors.append(f'Dòng {i}: thiếu transcript')
        elif not transcript.read_text(encoding='utf-8-sig').strip():errors.append(f'Dòng {i}: transcript trống')
    return {'total':len(rows),'errors':errors,'ready':bool(rows) and not errors}

def run_external_training(command,manifest,workdir=None):
    """Only run an explicitly configured local training command, never shell=True."""
    import shlex
    report=validate_manifest(manifest)
    if not report['ready']:raise ValueError('Dataset chưa hợp lệ: '+str(report['errors'][:5]))
    if not command:raise ValueError('Chưa cấu hình backend huấn luyện bên ngoài.')
    argv=shlex.split(command,posix=False)
    if not argv:raise ValueError('Lệnh huấn luyện trống.')
    argv=[x.replace('{manifest}',str(Path(manifest).resolve())) for x in argv]
    result=subprocess.run(argv,cwd=workdir,check=False,capture_output=True,text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return {'returncode':result.returncode,'stdout':result.stdout[-4000:],'stderr':result.stderr[-4000:]}
