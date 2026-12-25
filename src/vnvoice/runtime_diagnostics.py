"""Windows-friendly local dependency checks, without downloads or network access."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess


def ffmpeg_candidates(root=None):
    """Bounded discovery: explicit folders, portable, PATH and common installs."""
    project = Path(root or os.environ.get('VNVOICE_PORTABLE_ROOT') or Path(__file__).resolve().parents[2])
    folders = [os.environ.get(k) for k in ('VNVOICE_FFMPEG_BIN', 'FFMPEG_BIN')]
    folders += [project/'tools/ffmpeg/bin', project/'ffmpeg/bin', project.parent/'tools/ffmpeg/bin', project.parent/'ffmpeg/bin']
    if os.name == 'nt':
        for drive in ('C:', 'D:', 'G:'):
            folders.extend([Path(drive+'/ffmpeg/bin'), Path(drive+'/tool/ffmpeg/bin'), Path(drive+'/tools/ffmpeg/bin')])
        for key in ('ProgramFiles', 'LOCALAPPDATA'):
            if os.environ.get(key): folders.append(Path(os.environ[key])/'ffmpeg/bin')
        if os.environ.get('LOCALAPPDATA'):
            packages = Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages'
            for package in sorted(packages.glob('*FFmpeg*')):
                folders.extend(sorted(package.glob('*/bin')))
                folders.append(package/'bin')
    for name in ('ffmpeg', 'ffprobe'):
        found = shutil.which(name)
        if found: folders.append(Path(found).parent)
    seen = set()
    for folder in folders:
        if not folder: continue
        path = Path(str(folder).strip().strip('"')).expanduser()
        key = os.path.normcase(str(path.absolute()))
        if key not in seen:
            seen.add(key)
            yield path


def find_executable(name):
    """Resolve configured, bundled or common local executable locations."""
    exe = name + ('.exe' if os.name == 'nt' else '')
    for folder in ffmpeg_candidates():
        target = folder / exe
        if target.is_file(): return str(target)
    return shutil.which(name)


def validated_ffmpeg_folder(root=None):
    suffix = '.exe' if os.name == 'nt' else ''
    for folder in ffmpeg_candidates(root):
        try:
            for name in ('ffmpeg', 'ffprobe'):
                subprocess.run([str(folder/(name+suffix)), '-version'], check=True, timeout=10,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            return folder
        except (OSError, subprocess.SubprocessError):
            continue
    return None


def configure_ffmpeg():
    folder = validated_ffmpeg_folder()
    if folder is None: return ''
    os.environ['VNVOICE_FFMPEG_BIN'] = str(folder)
    entries = os.environ.get('PATH', '').split(os.pathsep)
    key = os.path.normcase(os.path.abspath(str(folder)))
    entries = [p for p in entries if p and os.path.normcase(os.path.abspath(p.strip('"'))) != key]
    os.environ['PATH'] = os.pathsep.join([str(folder), *entries])
    return str(folder)

def require_executable(name):
    path = find_executable(name)
    if not path:
        raise RuntimeError(
            f'Không tìm thấy {name}. Hãy cài FFmpeg (bao gồm ffmpeg.exe và ffprobe.exe) '
            'hoặc đặt VNVOICE_FFMPEG_BIN trỏ tới thư mục bin rồi khởi động lại VNVoice.'
        )
    return path


def dependency_report():
    """Produce a non-sensitive, user-readable local diagnostic report."""
    lines = ['KIỂM TRA MÔI TRƯỜNG VNVOICE']
    from .resource_runtime import cpu_budget, memory_snapshot
    memory = memory_snapshot()
    lines.append(f'Luồng CPU nhận dạng: {cpu_budget(snapshot=memory)}')
    if memory:
        rss = memory.get('rss')
        rss_text = f'{rss / 2**20:.0f} MiB' if rss is not None else 'không có dữ liệu'
        lines.append(f'RAM khả dụng: {memory["available"] / 2**30:.1f} GiB; tiến trình: {rss_text}')
    for executable in ('ffmpeg', 'ffprobe'):
        path = find_executable(executable)
        lines.append(f'{executable}: {path or "CHƯA CÓ"}')
    for module, label, hint in (
        ('faster_whisper', 'Whisper', 'uv sync --extra subtitle_offline'),
        ('sherpa_onnx', 'Sherpa ONNX', 'uv sync --extra speaker_diarization'),
        ('vieneu', 'VieNeu TTS', 'uv sync --extra tts_vieneu'),
    ):
        try:
            available = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            available = False
        lines.append(f'{label}: {"Đã cài" if available else "Chưa cài (" + hint + ")"}')
    return '\n'.join(lines)

# --- Read-only runtime snapshot (RC1089 balanced optimization) ---
# Kept in this existing module so dependency discovery and FFmpeg setup remain
# the single source of truth; this section never loads a model or initializes GPU.

def collect_runtime_diagnostics():
    """Return a JSON-safe resource snapshot without model execution."""
    import importlib.metadata as metadata
    import json
    import platform
    import sys
    from .resource_runtime import cpu_budget, disk_snapshot, hardware_memory_tier, memory_snapshot, resource_status

    memory = memory_snapshot()
    try:
        from .config import EXPORT_DIR
        disk = disk_snapshot(EXPORT_DIR)
    except Exception:
        disk = None
    try:
        runtime = resource_status()
    except Exception as exc:
        runtime = {"diagnostic_error": type(exc).__name__}

    service = sys.modules.get(__package__ + '.service')
    engine = getattr(service, 'engine', None) if service is not None else None
    loaded = bool(getattr(engine, 'ready', False)) if engine is not None else None
    if loaded is None:
        idle = sys.modules.get(__package__ + '.tts_idle')
        if idle is not None:
            try: loaded = bool(idle.has_ready())
            except Exception: pass
    try:
        from .tts_memory import policy_summary
        policy = policy_summary(memory, loaded=loaded)
    except Exception as exc:
        policy = f'Không đọc được chính sách TTS ({type(exc).__name__}).'

    def version(name):
        try: return metadata.version(name)
        except metadata.PackageNotFoundError: return None
        except Exception: return None

    modules = ('onnxruntime', 'vieneu', 'faster_whisper', 'ctranslate2', 'piper', 'PySide6', 'cv2', 'PIL', 'pytesseract', 'pdf2image', 'torch', 'psutil')
    availability = {}
    for name in modules:
        try: availability[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, ModuleNotFoundError): availability[name] = False

    return {
        'schema_version': 1,
        'application': {'name': 'VNVoice', 'version': version('vnvoice'),
                        'python': platform.python_version(),
                        'python_supported_by_project': (3, 11) <= sys.version_info[:2] < (3, 12)},
        'platform': {'system': platform.system(), 'release': platform.release(),
                     'machine': platform.machine(), 'logical_cpu_count': os.cpu_count()},
        'memory': {**(memory or {}), 'tier': hardware_memory_tier(memory),
                   'available_gib': round(memory['available']/2**30, 2) if memory else None,
                   'total_gib': round(memory['total']/2**30, 2) if memory and memory.get('total') else None},
        'disk': disk,
        'cpu_budget': cpu_budget(snapshot=memory),
        'model_coordination': runtime,
        'tts': {'loaded': loaded, 'policy': policy},
        'installed_libraries': availability,
        'optional_extras': {
            'subtitle_offline': {'ready': availability['faster_whisper'] and availability['ctranslate2'],
                                 'install_command': 'uv sync --extra subtitle_offline'},
            'ocr': {'ready': availability['cv2'] and availability['PIL'] and availability['pytesseract'] and availability['pdf2image'],
                    'install_command': 'uv sync --extra ocr'},
            'tts_vieneu': {'ready': availability['vieneu'],
                           'install_command': 'uv sync --extra tts_vieneu'},
        },
        'versions': {name: version(name) for name in ('vnvoice','numpy','onnxruntime','vieneu','faster-whisper','ctranslate2','piper-tts','PySide6','psutil')},
        'notes': ['Chẩn đoán chỉ đọc; không tải model, không khởi tạo CUDA và không thay đổi cấu hình.',
                  'GPU/NVENC cần được xác minh riêng bằng công cụ hệ điều hành.'],
    }


def write_runtime_diagnostics(path):
    """Write JSON atomically; an interrupted write never replaces a prior report."""
    import json
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.tmp')
    try:
        temporary.write_text(json.dumps(collect_runtime_diagnostics(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, target)
    finally:
        try: temporary.unlink(missing_ok=True)
        except OSError: pass
    return target


def main():
    import argparse
    import json
    parser = argparse.ArgumentParser(description='VNVoice read-only runtime diagnostics')
    parser.add_argument('--json', action='store_true', help='Print complete JSON snapshot')
    parser.add_argument('--save', metavar='PATH', help='Atomically save JSON snapshot')
    args = parser.parse_args()
    report = collect_runtime_diagnostics()
    if args.save: write_runtime_diagnostics(args.save)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        app, mem = report['application'], report['memory']
        print('VNVOICE RUNTIME DIAGNOSTICS (read-only)')
        print(f"Version: {app['version'] or 'source checkout'} | Python: {app['python']}")
        print(f"Python supported by project: {'YES' if app['python_supported_by_project'] else 'NO'}")
        print(f"RAM: {mem['available_gib']} GiB available / {mem['total_gib']} GiB total ({mem['tier']})")
        print(f"CPU budget: {report['cpu_budget']} threads")
        print(f"TTS model loaded: {report['tts']['loaded']}")
        print(report['tts']['policy'])
        print('Runtime counters:', json.dumps(report['model_coordination'], ensure_ascii=False))
        if args.save: print(f'Saved: {Path(args.save)}')


if __name__ == '__main__':
    main()
