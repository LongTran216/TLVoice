"""Static offline candidate inventory. Never claim successful inference."""
from pathlib import Path
import subprocess
import sys
import importlib.util
import re

WHISPER_NAMES = ('tiny', 'base', 'small', 'medium', 'large-v3-turbo', 'large-v3')


def portable_name(source_root=None):
    source_root = Path(source_root or Path(__file__).resolve().parents[1])
    spec = importlib.util.spec_from_file_location("portable_release_source", Path(__file__).resolve().parents[1] / "run_vnvoice.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    version = module.source_release(source_root)
    match = re.fullmatch(r"(\d+)\.\d+\.\d+rc(\d+)", version)
    if not match:
        raise ValueError(f"Unsupported portable release: {version}")
    return f"VNVoice_Studio_{match[1]}_RC{match[2]}"


def _bundled_file(root, path):
    try:
        resolved = path.resolve(strict=True)
        return resolved.is_relative_to(root.resolve()) and resolved.is_file() and resolved.stat().st_size > 0
    except (OSError, RuntimeError):
        return False


def vieneu_turbo_inventory(root):
    """Both ONNX assets must exist in one bundled Turbo snapshot, not split across versions."""
    repo = root/'models/hf_home/hub/models--pnnbao-ump--VieNeu-TTS-v3-Turbo'
    # Case-insensitive lookup on all platforms for Windows-built inventories.
    hub = repo.parent
    for candidate in hub.glob('models--*'):
        if candidate.name.casefold() != repo.name.casefold():
            continue
        for snapshot in (candidate/'snapshots').glob('*'):
            if snapshot.is_dir() and all(any(_bundled_file(root, p) for p in snapshot.rglob(name))
                        for name in ('vieneu_prefill.onnx','vieneu_decode_step.onnx')):
                return True
    return False


def verify(root, models_only=False):
    root = Path(root).resolve()
    checks={
        'exe':root/(portable_name()+'.exe'),
        'ffmpeg':root/'tools/ffmpeg/bin/ffmpeg.exe',
        'ffprobe':root/'tools/ffmpeg/bin/ffprobe.exe',
        'sherpa_segmentation':root/'models/sherpa_onnx/segmentation.onnx',
        'sherpa_embedding':root/'models/sherpa_onnx/embedding.onnx',
    }
    if models_only:
        for key in ("exe", "ffmpeg", "ffprobe"):
            del checks[key]
    failed=[]
    if not any(all(_bundled_file(root,d/f) for f in ('model.bin','config.json','tokenizer.json')) for d in (root/'models/whisper'/name for name in WHISPER_NAMES)):
        failed.append('complete Whisper model')
    turbo = vieneu_turbo_inventory(root)
    print('VieNeu Turbo ONNX inventory:', 'FILES OK' if turbo else 'MISSING / OUTSIDE BUNDLE')
    if not turbo: failed.append('VieNeu Turbo ONNX inventory')
    for name,path in checks.items():
        good=_bundled_file(root,path); print('OK' if good else 'MISSING',name,path)
        if not good: failed.append(name)
    for name in ('paraformer-zh','sensevoice'):
        folder=root/'models'/'asr'/name
        good=all(_bundled_file(root,folder/f) for f in ('model.int8.onnx','tokens.txt'))
        print('OPTIONAL ASR',name,'FILES OK' if good else 'NOT INSTALLED / INCOMPLETE')
        if folder.exists() and not good: failed.append(name+' incomplete')
    for name in ('ffmpeg','ffprobe'):
        if models_only: break
        exe=checks[name]
        if _bundled_file(root,exe):
            try:
                result=subprocess.run([str(exe),'-version'],capture_output=True,text=True,timeout=15,
                                      creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                print(name,'version check:',result.returncode)
                if result.returncode: failed.append(name+' execution')
            except (OSError,subprocess.TimeoutExpired) as exc:
                print(name,'execution failed:',type(exc).__name__);failed.append(name+' execution')
    print('NOTE: static checks do not verify codec assets, actual model inference or GUI startup.')
    if failed: print('FAILED:', ', '.join(failed))
    return failed


if __name__=='__main__':
    if sys.argv[1:2] == ['--models']:
        sys.exit(int(bool(verify(sys.argv[2], models_only=True))))
    if sys.argv[1:] == ['--name']:
        print(portable_name())
        sys.exit(0)
    sys.exit(1 if verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()) else 0)
