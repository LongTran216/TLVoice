"""Local CPU calibration, explicit enrollment, fail closed on incompatible host."""
import json
import os
import platform
from hashlib import sha256
from importlib import metadata
from pathlib import Path
from .atomic_storage import write_json


def identity():
    try:
        return dict(schema=1, host=platform.node(), system=platform.system(),
                    machine=platform.machine(), processor=os.environ.get('PROCESSOR_IDENTIFIER') or platform.processor(),
                    cpu_count=os.cpu_count(), sdk=metadata.version('vieneu'),
                    ort=metadata.version('onnxruntime'), backend='onnx-default-cpu',
                    engine_env_sha256=sha256(json.dumps({k:v for k,v in os.environ.items() if k.startswith('VIENEU_')}, sort_keys=True).encode('utf-8')).hexdigest(),
                    engine_sha256=sha256(Path(__file__).with_name('engine.py').read_bytes()).hexdigest())
    except (metadata.PackageNotFoundError, OSError):
        return None


def settings_path():
    from .config import DATA_DIR
    return DATA_DIR / 'tts_cpu_calibration.json'


def load_threads():
    try:
        current = identity()
        if current is None: return None
        path = settings_path()
        if path.stat().st_size > 16384: return None
        obj = json.loads(path.read_text(encoding='utf-8'))
        n = obj.get('threads')
        if obj.get('identity') == current and type(n) is int and 1 <= n <= 8:
            return n
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return None


def save_threads(n, expected_identity):
    if type(n) is not int or not 1 <= n <= 8 or expected_identity is None or identity() != expected_identity:
        raise ValueError('Không thể lưu cấu hình CPU: môi trường không xác định hoặc đã thay đổi.')
    path = settings_path()
    write_json(path, dict(identity=expected_identity, threads=n),
               create_parent=True, allow_nan=True)


def clear_threads():
    settings_path().unlink(missing_ok=True)
